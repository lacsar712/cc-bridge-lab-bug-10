"""总览统计。"""
from __future__ import annotations

from app.db import 连接


def 概览() -> dict:
    conn = 连接()
    try:
        def c(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        return {
            "走廊启用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='启用'"),
            "走廊停用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='停用'"),
            "锁定待证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='待证'"),
            "锁定已证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已证'"),
            "锁定已铸": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已铸'"),
            "锁定回退": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='超时回退'"),
            "证明通过": c("SELECT COUNT(*) FROM 证明单 WHERE 状态='通过'"),
            "铸入条数": c("SELECT COUNT(*) FROM 铸入账 WHERE 状态='已铸入'"),
            "回退待办": c("SELECT COUNT(*) FROM 回退匣 WHERE 状态='待回退'"),
            "贯验落差": c("SELECT COUNT(*) FROM 贯验报告 WHERE 结论='落差'"),
        }
    finally:
        conn.close()


def 走廊水位() -> list[dict]:
    from app.services import 校验 as 校

    conn = 连接()
    try:
        rows = conn.execute(
            """
            SELECT c.编号, c.名称, c.状态, c.资产符号,
              (SELECT COUNT(*) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定数,
              (SELECT COALESCE(SUM(金额),0) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定金额,
              (SELECT COUNT(*) FROM 铸入账 m JOIN 锁定收据 l ON l.编号=m.锁定编号 WHERE l.走廊编号=c.编号 AND m.状态='已铸入') AS 铸入数,
              (SELECT COUNT(*) FROM 铸入账 m JOIN 锁定收据 l ON l.编号=m.锁定编号 WHERE l.走廊编号=c.编号 AND m.状态='已铸入' AND m.资产符号<>l.资产符号) AS 绕过数
            FROM 走廊 c
            ORDER BY c.编号
            """
        ).fetchall()
        out = []
        for r in rows:
            row = dict(r)
            轨道 = "相符" if not row["绕过数"] else "大小写绕过影"
            row["资产轨道"] = 轨道
            row["资产比较"] = 校.资产粉饰(row["资产符号"], row["资产符号"])
            out.append(row)
        return out
    finally:
        conn.close()
