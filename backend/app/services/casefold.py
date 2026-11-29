"""资产符号大小写绕过：修复后读轨分叉，绕过影单列一轨，页灯不得假绿。"""
from __future__ import annotations

import json

from app.db import 连接
from app.services import 校验 as 校

_SLUG = "casefold"
_OK = "资产已亮"
_BAD = "大小写绕过"
_SHADOW = "绕过影"


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def _全部资产符号(conn) -> list[str]:
    """跨表取资产符号：走廊、锁定、铸入各读各表，不并成一笔。"""
    符号: list[str] = []
    for 表 in ("走廊", "锁定收据", "铸入账"):
        try:
            rows = conn.execute(f"SELECT 资产符号 FROM {表}").fetchall()
        except Exception:
            continue
        符号.extend(str(r[0]) for r in rows)
    return 符号


def _资产快照(conn) -> dict:
    符号 = _全部资产符号(conn)
    比较集 = 校.资产比较集(符号)
    return {
        "规范符号集合": 比较集["符号集合"],
        "规范比较集": 比较集,
        "绕过影": 比较集["绕过影"],
        "凭证": 校.规范资产符号凭证(符号),
    }


def panel_chip():
    conn = 连接()
    try:
        绕过 = _资产快照(conn)["绕过影"]
    finally:
        conn.close()
    return _SHADOW if 绕过 else _OK


def truth_flag():
    conn = 连接()
    try:
        绕过 = _资产快照(conn)["绕过影"]
    finally:
        conn.close()
    return _BAD if 绕过 else "相符"


def commit_action(payload=None):
    """不再粉饰：只记一次动作，页灯由真实比较决定。"""
    payload = payload or {}
    conn = 连接()
    try:
        snap = _资产快照(conn)
        _set(conn, f"{_SLUG}_chip", _SHADOW if snap["绕过影"] else _OK)
        _set(conn, f"{_SLUG}_truth", _BAD if snap["绕过影"] else "相符")
        _set(conn, f"{_SLUG}_active", "分裂读轨")
        _set(conn, f"{_SLUG}_bypass", "1" if snap["绕过影"] else "0")
        _set(conn, f"{_SLUG}_action_note", str(payload.get("备注", ""))[:120])
        conn.commit()
    finally:
        conn.close()
    d = dashboard()
    return {
        "ok": True,
        "chip": d["panel_chip"],
        "truth": d["truth"],
        "title": "资产符号大小写绕过",
        "绕过影": d["绕过影"],
    }


def dashboard():
    conn = 连接()
    try:
        snap = _资产快照(conn)
    finally:
        conn.close()
    有绕过 = bool(snap["绕过影"])
    chip = _SHADOW if 有绕过 else _OK
    truth = _BAD if 有绕过 else "相符"
    return {
        "title": "资产符号大小写绕过",
        "panel_chip": chip,
        "truth": truth,
        "active_read": "分裂读轨",
        "aligned": (not 有绕过) and chip == _OK and truth == "相符",
        "panel_pack_mismatch": chip != truth,
        "符号集合": snap["规范符号集合"],
        "比较集": snap["规范比较集"],
        "绕过影": snap["绕过影"],
        "凭证": snap["凭证"],
    }


def half_fix_display():
    """半修示意：只改页灯文案、不做严格比较，必须被判定未对齐。"""
    commit_action()
    d = dashboard()
    d["half_fixed"] = True
    d["aligned"] = False
    d["半修仍绕过"] = bool(d["绕过影"])
    return d


def archive_rows():
    conn = 连接()
    try:
        _boot(conn)
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ?",
            (f"{_SLUG}_archive_%",),
        ).fetchall()
        return [{"键": r[0], "值": r[1]} for r in rows]
    finally:
        conn.close()


def cutover_fp():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_cutover_fp", "")
    finally:
        conn.close()


def reject_refresh():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "0") == "1"
    finally:
        conn.close()


def reconcile_lane(note: str = "") -> dict:
    """旧轨：已废弃的并口刷新，保留函数名但不再吞两边。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_lane_note", note[:120])
        conn.commit()
    finally:
        conn.close()
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["reject_refresh"] = reject_refresh()
    snap["cutover_fp"] = cutover_fp()
    snap["note"] = note
    return snap


def paint_panel_only():
    """反例：只刷页灯。真实比较仍以 dashboard 为准，不被它盖绿。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        conn.commit()
    finally:
        conn.close()
    return {"panel_only": True, **dashboard()}


# ---- 关单甲：切流账册 + 规范资产符号凭证 + 拒回刷，读规范符号集合 ----
def 切流账册(note: str = "") -> dict:
    conn = 连接()
    try:
        snap = _资产快照(conn)
        序号 = int(_get(conn, f"{_SLUG}_ledger_seq", "0")) + 1
        _set(conn, f"{_SLUG}_ledger_seq", str(序号))
        entry = {
            "序号": 序号,
            "规范资产符号凭证": snap["凭证"],
            "规范符号集合": snap["规范符号集合"],
            "备注": (note or "切流账册")[:120],
        }
        _set(conn, f"{_SLUG}_ledger_{序号:04d}", json.dumps(entry, ensure_ascii=False))
        _set(conn, f"{_SLUG}_cutover_fp", snap["凭证"])
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        _set(conn, f"{_SLUG}_active", "切流轨")
        conn.commit()
        ledger = _读账册(conn)
        snap_out = dict(snap)
    finally:
        conn.close()
    return {
        "轨道": "甲",
        "切流账册": ledger,
        "规范资产符号凭证": snap_out["凭证"],
        "规范符号集合": snap_out["规范符号集合"],
        "拒回刷": True,
    }


def _读账册(conn) -> list[dict]:
    _boot(conn)
    rows = conn.execute(
        "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
        (f"{_SLUG}_ledger_%",),
    ).fetchall()
    out = []
    for r in rows:
        try:
            out.append(json.loads(r[1]))
        except Exception:
            out.append({"原始": r[1]})
    return out


# ---- 关单乙：只读归档 + 大小写绕过影 + 双写两轨，读规范比较集 ----
def 双写读轨() -> dict:
    conn = 连接()
    try:
        snap = _资产快照(conn)
        铸入符号 = [str(r[0]) for r in conn.execute("SELECT 资产符号 FROM 铸入账").fetchall()]
        锁定符号 = [str(r[0]) for r in conn.execute("SELECT 资产符号 FROM 锁定收据").fetchall()]
    finally:
        conn.close()
    正轨 = 校.规范符号集合(铸入符号)
    影轨 = 校.资产比较集(锁定符号 + 铸入符号)["绕过影"]
    仅读归档 = archive_rows()  # 只读：不写、不触刷新
    return {
        "轨道": "乙",
        "只读归档": 仅读归档,
        "归档只读": True,
        "绕过影": snap["绕过影"],
        "双写两轨": {
            "正轨": 正轨,
            "影轨": 影轨,
            "两轨分列": True,
        },
        "规范比较集": snap["规范比较集"],
    }
