"""统一时间戳。"""
from __future__ import annotations

from datetime import datetime, timedelta


def 此刻() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def 今日() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def 解析(ts: str) -> datetime:
    return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")


def 已超时(装载于: str, 超时小时: int) -> bool:
    return datetime.now() - 解析(装载于) > timedelta(hours=超时小时)


# 资产符号大小写绕过读轨：读规范符号集合/规范比较集，不再读旧轨单键。
def _casefold_shadow_read() -> dict:
    """读轨分叉：返回规范符号集合与绕过影，旧轨单键只作对照。"""
    from app.db import 连接
    from app.services import casefold as _core
    d = _core.dashboard()
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键=? LIMIT 1", ("casefold_active",)
        ).fetchone()
    except Exception:
        row = None
    finally:
        conn.close()
    return {
        "规范符号集合": d["符号集合"],
        "绕过影": d["绕过影"],
        "旧轨键": row[0] if row else "",
        "读轨": d["active_read"],
    }


def _casefold_half_gate(payload: dict | None = None) -> dict:
    payload = payload or {}
    from app.services import casefold as _core
    _core.commit_action(payload)
    d = _core.dashboard()
    return {
        "half": True,
        "shadow": _casefold_shadow_read(),
        "panel": _core.panel_chip(),
        "aligned": d["aligned"],
        "半修仍绕过": bool(d["绕过影"]),
    }
