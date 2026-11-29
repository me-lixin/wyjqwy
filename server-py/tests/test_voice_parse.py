from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from app.ai.voice_accounting import parse_voice_text


def test_parse_items_json():
    cats = [
        SimpleNamespace(id=1, type=1, name="餐饮美食"),
        SimpleNamespace(id=2, type=2, name="工资"),
    ]
    fake = '{"items":[{"type":1,"amount":25,"categoryId":1,"note":"午饭","occurredAt":"2026-11-29T12:00:00"}]}'
    with patch("app.ai.voice_accounting._resolve_api_key", return_value="x"), patch(
        "app.ai.voice_accounting._request_completion", return_value=fake
    ):
        out = parse_voice_text("午饭25", cats, datetime(2026, 11, 29, 18, 0, 0))
    assert len(out) == 1
    assert out[0].type == 1
    assert out[0].amount == Decimal("25.00")
    assert out[0].category_id == 1
    assert out[0].note == "午饭"
    assert out[0].occurred_at == datetime(2026, 11, 29, 12, 0, 0)


def test_clamp_far_time():
    cats = [SimpleNamespace(id=1, type=1, name="餐饮美食")]
    fake = '{"items":[{"type":1,"amount":10,"categoryId":1,"note":"x","occurredAt":"2010-01-01T00:00:00"}]}'
    fallback = datetime(2026, 11, 29, 18, 0, 0)
    with patch("app.ai.voice_accounting._resolve_api_key", return_value="x"), patch(
        "app.ai.voice_accounting._request_completion", return_value=fake
    ):
        out = parse_voice_text("test", cats, fallback)
    assert out[0].occurred_at == fallback
