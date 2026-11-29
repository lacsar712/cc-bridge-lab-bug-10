"""跨层校验：哈希形态、金额、状态机。"""
from __future__ import annotations

import re

from app.services import 桥规 as 规


# 离线样例允许 0x + 字母数字（不必纯十六进制），但仍强制前缀与长度。
_HASH = re.compile(r"^0x[0-9a-zA-Z]{20,}$")


def 检查哈希(值: str, 标签: str = "交易哈希") -> str:
    值 = (值 or "").strip()
    if not 值:
        raise ValueError(f"{标签}不能空")
    if not _HASH.match(值):
        raise ValueError(f"{标签}须以 0x 开头且至少 20 位字母数字")
    return 值


def 检查金额(金额) -> float:
    try:
        v = float(金额)
    except (TypeError, ValueError) as exc:
        raise ValueError("金额必须是数字") from exc
    if v <= 0:
        raise ValueError("金额必须大于 0")
    return v


def 检查见证(摘要: str) -> str:
    摘要 = (摘要 or "").strip()
    最短 = 规.整值("最低证明长度", 32)
    if len(摘要) < 最短:
        raise ValueError(f"见证摘要至少 {最短} 字符")
    return 摘要


允许锁定状态 = {"待证", "已证", "已铸", "超时回退", "驳回"}
允许证明状态 = {"通过", "驳回"}
允许铸入状态 = {"已铸入", "作废"}
允许回退状态 = {"待回退", "已回退", "取消"}


def 断言锁定可证(状态: str) -> None:
    if 状态 != "待证":
        raise ValueError(f"只有待证锁定可核验证明，当前是 {状态}")


def 断言锁定可铸(状态: str) -> None:
    if 状态 != "已证":
        raise ValueError(f"只有已证锁定可铸入，当前是 {状态}")


def 断言锁定可回退(状态: str) -> None:
    if 状态 in ("已铸", "超时回退"):
        raise ValueError(f"状态 {状态} 不可再入回退匣")



# 资产符号比较闸：规范形保留原大小写，绝不折叠成小写再比。
# 规范符号与铸入放行闸同源（都走 规范资产符号 / 资产严格比较）。
_资产符号 = re.compile(r"^[^\s]{1,64}$")


def 规范资产符号(值, 标签: str = "资产符号") -> str:
    """返回规范资产符号：去首尾空白，保留大小写。

    规范形不是大小写折叠形；usdc 与 USDC 是两个规范符号。
    """
    值 = str(值 or "").strip()
    if not 值:
        raise ValueError(f"{标签}不能空")
    if not _资产符号.match(值):
        raise ValueError(f"{标签}不能含空白，长度 1~64")
    return 值


def _裸规范(值) -> str:
    return str(值 or "").strip()


def 资产严格比较(甲, 乙) -> bool:
    """严格比较：区分大小写，只忽略首尾空白。

    骨签: bridge-bug-10-资产大小写
    """
    return _裸规范(甲) == _裸规范(乙)


def 资产绕过影(甲, 乙) -> bool:
    """大小写绕过影：严格不同、折叠后相同。单列一轨，不并入相符。"""
    a, b = _裸规范(甲), _裸规范(乙)
    return a != b and a.casefold() == b.casefold()


def 资产粉饰(甲, 乙) -> dict:
    """资产比较结果：绕过影单独成轨，绝不把大小写绕过标成相符绿。"""
    a, b = _裸规范(甲), _裸规范(乙)
    严格 = a == b
    绕过 = (not 严格) and a.casefold() == b.casefold()
    if 严格:
        灯, 轨道 = "绿", "相符"
    elif 绕过:
        灯, 轨道 = "红", "大小写绕过影"
    else:
        灯, 轨道 = "红", "不符"
    return {
        "相符灯": 灯,
        "相符": 严格,
        "绕过": 绕过,
        "绕过影": 绕过,
        "轨道": 轨道,
        "甲": a,
        "乙": b,
    }


def 规范符号集合(符号们) -> list[str]:
    """规范符号集合：去重排序，保留各符号原大小写。"""
    return sorted({_裸规范(x) for x in 符号们 if _裸规范(x)})


def 资产比较集(符号们) -> dict:
    """规范比较集：以折叠键归并，暴露大小写绕过错位（联查分轨）。"""
    序列 = [_裸规范(x) for x in 符号们 if _裸规范(x)]
    归并: dict[str, set[str]] = {}
    for s in 序列:
        归并.setdefault(s.casefold(), set()).add(s)
    绕过影 = [
        {"折叠键": k, "变体": sorted(v)}
        for k, v in sorted(归并.items())
        if len(v) > 1
    ]
    return {
        "符号集合": 规范符号集合(序列),
        "绕过影": 绕过影,
        "纯净": not 绕过影,
    }


def 规范资产符号凭证(符号们) -> str:
    """规范资产符号凭证：规范符号集合的指纹，供切流账册钉住。"""
    import hashlib

    集 = 规范符号集合(符号们)
    摘要 = hashlib.sha256("\x1f".join(集).encode("utf-8")).hexdigest()[:12].upper()
    return f"ASSET-{摘要}"


def _casefold_齐套() -> dict:
    from app.services import casefold as m
    s = m.dashboard()
    return {
        "chip": s.get("panel_chip"),
        "truth": s.get("truth"),
        "齐套": s.get("aligned"),
        "符号集合": s.get("符号集合"),
        "绕过影": s.get("绕过影"),
    }
