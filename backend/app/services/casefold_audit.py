"""资产符号大小写绕过审计汇总（联查分轨，不并账）。"""
from __future__ import annotations

from app.services import casefold as core
from app.services import casefold_cutover as cut
from app.services import casefold_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
        "轨道分列": ["core", "cutover", "dual"],
    }
