# wyjqwy Python 后端（FastAPI）

与 Java `server/` 接口契约兼容的 Python 实现，目标是降低内存占用。

## 运行

```bash
cd server-py
cp .env.example .env   # 填写 DB / JWT / AI key
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8089
```

默认端口 `8089`，可与现有 Nginx `26426 -> 8089` 反代对齐。

## 数据库

复用现有 MySQL 库 `wyjqwy`。新环境可按顺序执行 `sql/V1`～`V4`。

## 部署

```bash
bash push.sh
```

远端目录默认 `/home/python/wyjqwy`，由 `start.sh` 管理单 worker Uvicorn 进程。

## 与 Java 并存

本分支保留 `server/`（Java）。切流时停掉 Java 进程，启动本服务即可；Android 无需改动。
