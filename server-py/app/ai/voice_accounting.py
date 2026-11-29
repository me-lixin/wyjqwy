from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import httpx

from app.common.exceptions import BizException
from app.config import get_settings
from app.db.models import Category


@dataclass
class ParsedVoiceTransaction:
    type: int
    amount: Decimal
    category_id: int
    note: str | None
    occurred_at: datetime


def parse_voice_text(
    voice_text: str,
    categories: list[Category],
    fallback_occurred_at: datetime,
) -> list[ParsedVoiceTransaction]:
    if not _resolve_api_key():
        raise BizException("AI API key 未配置")
    content = _request_completion(voice_text, categories)
    try:
        root = json.loads(content)
        if isinstance(root, list):
            return _parse_array_elements(root, fallback_occurred_at, "AI 返回的数组为空或无效")
        if isinstance(root, dict):
            items = root.get("items")
            if isinstance(items, list):
                return _parse_array_elements(items, fallback_occurred_at, "AI 返回的 items 为空或无效")
            if "type" in root and "amount" in root and "categoryId" in root:
                return [_parse_item(root, fallback_occurred_at)]
    except BizException:
        raise
    except Exception:
        pass
    raise BizException('AI 返回格式无法解析：需 { "items": [ ... ] } 或等价的 object[]')


def _parse_array_elements(
    array: list,
    fallback_occurred_at: datetime,
    if_empty: str,
) -> list[ParsedVoiceTransaction]:
    out: list[ParsedVoiceTransaction] = []
    for el in array:
        if isinstance(el, dict):
            out.append(_parse_item(el, fallback_occurred_at))
    if not out:
        raise BizException(if_empty)
    return out


def _parse_item(root: dict, fallback_occurred_at: datetime) -> ParsedVoiceTransaction:
    type_ = int(root.get("type") or 0)
    if type_ not in (1, 2):
        raise BizException("AI 解析失败：type 无效")
    amount = Decimal(str(root.get("amount", 0))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount <= 0:
        raise BizException("AI 解析失败：amount 无效")
    category_id = int(root.get("categoryId") or 0)
    if category_id <= 0:
        raise BizException("AI 解析失败：categoryId 无效")
    note = root.get("note")
    if note is not None:
        note = str(note)
    occurred_at = fallback_occurred_at
    raw = root.get("occurredAt")
    if raw is not None and str(raw).strip():
        text = str(raw).strip()
        try:
            occurred_at = datetime.fromisoformat(text)
        except ValueError:
            try:
                occurred_at = datetime.fromisoformat(text.replace(" ", "T"))
            except ValueError:
                occurred_at = fallback_occurred_at
    from dateutil.relativedelta import relativedelta

    min_allowed = fallback_occurred_at - relativedelta(months=10)
    max_allowed = fallback_occurred_at + relativedelta(months=10)
    if occurred_at < min_allowed or occurred_at > max_allowed:
        occurred_at = fallback_occurred_at
    return ParsedVoiceTransaction(
        type=type_,
        amount=amount,
        category_id=category_id,
        note=note,
        occurred_at=occurred_at,
    )


def _request_completion(voice_text: str, categories: list[Category]) -> str:
    system_prompt = f"""
你是记账助手。请根据用户输入，对照我提供的分类列表，解析出结构化记账明细。
【分类匹配原则】—— 重点：
1. 互联网服务：所有软件订阅、会员（如：谷歌会员、iCloud、视频会员）、游戏充值归入“休闲娱乐”。
2. 电子产品：购买手机、电脑、耳机等硬件归入“数码电器”。
3. 餐饮：仅限吃饭、外卖、奶茶、买菜。
4. 默认规则：如果语义模糊，优先匹配名称包含该关键词的分类；若完全不相关，归入“其他支出”)。
5. 优化规则：如果语义匹配多个分类，选择相关度高的分类，比如分类中餐饮、零食、奶茶、果茶，用户输入了奶茶，优先匹配奶茶分类，其次是果茶、其次是零食最后是餐饮)。
【输出要求】
只返回一个标准 JSON 对象，不要解释，不要 Markdown 块。
根结构：{{ "items": [ {{ ... }} ] }}
字段要求：
- type: 1(支出), 2(收入)
- amount: 正数
- categoryId: 必须从给定的 id 中选择
- note: 简短备注（不超6字）
- occurredAt: 本地时间，格式必须为 yyyy-MM-ddTHH:mm:ss
时间规则：
如果用户输入里有明确时间（含可确定的年月日），occurredAt 就用用户输入的时间
当前时间是{datetime.now().replace(microsecond=0).isoformat()}，如果用户输入里面包含了今天，昨天，前天，大前天，上周上个月之类的词汇则根据当前时间去计算
如果没有识别出时间，或无法确认具体的年月信息，则 occurredAt 使用当前时间
即使识别到时间，也必须在“当前时间前后10个月”内；超出10个月范围一律使用当前时间。
""".strip()

    user_payload = {
        "voiceText": voice_text,
        "categories": [{"id": c.id, "type": c.type, "name": c.name} for c in categories],
    }
    provider = _resolve_provider()
    if provider == "bailian":
        return _request_openai_compatible(
            get_settings().bailian_base_url,
            get_settings().bailian_api_key,
            get_settings().bailian_model,
            get_settings().bailian_temperature,
            system_prompt,
            user_payload,
            "百炼",
        )
    if provider == "google":
        return _request_google(system_prompt, user_payload)
    if provider == "zhipu":
        return _request_openai_compatible(
            get_settings().zhipu_base_url,
            get_settings().zhipu_api_key,
            get_settings().zhipu_model,
            0.1,
            system_prompt,
            user_payload,
            "智谱",
        )
    raise BizException(f"不支持的 AI 提供商：{get_settings().ai_provider}")


def _request_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    temperature: float,
    system_prompt: str,
    user_payload: dict[str, Any],
    provider_label: str,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
    }
    try:
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=body,
            )
            data = resp.json() if resp.content else {}
            if resp.status_code >= 400:
                err = data.get("error") if isinstance(data, dict) else None
                if isinstance(err, dict) and err.get("message"):
                    raise BizException(f"{provider_label} AI 调用失败：{err['message']}")
                raise BizException(f"{provider_label} AI 调用失败：HTTP {resp.status_code}")
    except BizException:
        raise
    except httpx.HTTPError as e:
        raise BizException(f"{provider_label} AI 调用失败：{e}") from e
    error = data.get("error") if isinstance(data, dict) else None
    if isinstance(error, dict) and error.get("message"):
        raise BizException(f"{provider_label} AI 调用失败：{error['message']}")
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise BizException(f"{provider_label} AI 接口响应解析失败") from None
    if not content:
        raise BizException(f"{provider_label} AI 返回为空")
    return content


def _request_google(system_prompt: str, user_payload: dict[str, Any]) -> str:
    settings = get_settings()
    url = (
        f"{settings.google_base_url.rstrip('/')}/v1beta/models/"
        f"{settings.google_model}:generateContent"
    )
    combined = system_prompt + "\n\n用户输入(JSON)：\n" + json.dumps(user_payload, ensure_ascii=False)
    body = {
        "contents": [{"role": "user", "parts": [{"text": combined}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    try:
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(url, params={"key": settings.google_api_key}, json=body)
            data = resp.json() if resp.content else {}
            if resp.status_code >= 400:
                raise BizException(f"Google AI 调用失败：HTTP {resp.status_code}")
    except BizException:
        raise
    except httpx.HTTPError as e:
        raise BizException(f"Google AI 调用失败：{e}") from e
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        raise BizException("Google AI 接口响应解析失败") from None
    if not parts:
        raise BizException("AI 返回为空")
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    if not text.strip():
        raise BizException("AI 返回为空")
    return text


def _resolve_provider() -> str:
    p = (get_settings().ai_provider or "bailian").strip().lower()
    if p in ("dashscope", "aliyun"):
        return "bailian"
    return p


def _resolve_api_key() -> str:
    provider = _resolve_provider()
    settings = get_settings()
    if provider == "bailian":
        return settings.bailian_api_key
    if provider == "google":
        return settings.google_api_key
    if provider == "zhipu":
        return settings.zhipu_api_key
    return ""
