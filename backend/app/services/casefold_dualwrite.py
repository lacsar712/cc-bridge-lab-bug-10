"""资产符号大小写绕过双写（关单乙）：只读归档 + 绕过影 + 双写两轨。"""
from __future__ import annotations

from app.services import casefold as core


def dual_board():
    """双写看板：正轨与影轨分列，不并成一个快照口充数。"""
    return core.双写读轨()


def apply_dualwrite(note: str = "") -> dict:
    out = core.双写读轨()
    out["note"] = (note or "dualwrite")[:120]
    out["truth"] = core.truth_flag()
    return out


def mirror_live_flag(live: str = "") -> dict:
    d = core.双写读轨()
    return {
        "live_flag": live or "",
        "dual_chip": core.panel_chip(),
        "mismatch": not d["规范比较集"]["纯净"],
        "两轨": d["双写两轨"],
    }
