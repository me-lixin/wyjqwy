#!/usr/bin/env python3
"""Local API smoke test against configured MySQL."""
from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main() -> int:
    c = TestClient(app)
    uname = f"smoke{random.randint(10000, 99999)}"
    pwd = "testpass1"

    assert c.post("/api/auth/register", json={"username": uname, "password": pwd}).json()["code"] == 0
    tokens = c.post("/api/auth/login", json={"username": uname, "password": pwd}).json()["data"]
    auth = {"Authorization": f"Bearer {tokens['accessToken']}"}

    cats = c.get("/api/categories", headers=auth).json()["data"]
    expense = next(x for x in cats if x["type"] == 1)
    now = datetime.now().replace(microsecond=0).isoformat()
    tx_id = c.post(
        "/api/transactions",
        headers=auth,
        json={"type": 1, "amount": 1.23, "categoryId": expense["id"], "note": "smoke", "occurredAt": now},
    ).json()["data"]

    page = c.get("/api/transactions", headers=auth, params={"page": 1, "size": 20}).json()["data"]
    assert page["total"] >= 1
    assert "records" in page

    frm = (datetime.now() - timedelta(days=7)).replace(microsecond=0).isoformat()
    to = (datetime.now() + timedelta(days=1)).replace(microsecond=0).isoformat()
    stats = c.get("/api/stats/summary", headers=auth, params={"from": frm, "to": to}).json()["data"]
    assert "totalExpense" in stats

    c.delete(f"/api/transactions/{tx_id}", headers=auth)
    print("smoke ok", uname)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
