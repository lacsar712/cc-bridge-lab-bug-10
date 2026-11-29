"""资产符号大小写绕过切流（关单甲）：读规范符号集合，凭证同源。"""
from __future__ import annotations

from app.services import casefold as core


def board():
    """切流看板：只读规范符号集合/凭证，不掺旧轨快照。"""
    return {
        "轨道": "甲",
        "切流账册": core.切流账册("看板读取"),
        "规范资产符号凭证": core.dashboard()["凭证"],
        "规范符号集合": core.dashboard()["符号集合"],
        "拒回刷": True,
    }


def append_cutover(ref_id: int, note: str = "") -> dict:
    d = core.切流账册(note or f"cutover-{ref_id}")
    d["ref_id"] = ref_id
    return d


def stale_refresh_guard() -> dict:
    return {
        "拒回刷": True,
        "stale": False,
        "凭证": core.dashboard()["凭证"],
        "chip": core.panel_chip(),
    }
