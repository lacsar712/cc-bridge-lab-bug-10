"""修后约束：规范符号与铸入校验同源，联查分轨，半修不得充数。"""
import pytest

from app.services import 校验 as 校


def test_规范符号与铸入校验同源():
    # 规范形即严格形：不折叠大小写
    assert 校.规范资产符号(" usdc ") == "usdc"
    assert 校.规范资产符号("USDC") == "USDC"
    assert 校.资产绕过影("USDC", "usdc") is True
    assert 校.资产严格比较("USDC", "USDC") is True
    assert 校.资产严格比较("USDC", "usdc") is False
    # 铸入放行闸同一比较函数
    from app.services import 铸入 as mint

    assert mint.校.资产严格比较 is 校.资产严格比较


def test_联查分轨不并账():
    比较集 = 校.资产比较集(["USDC", "usdc", "USDT"])
    assert 比较集["符号集合"] == ["USDC", "USDT", "usdc"]
    assert 比较集["纯净"] is False
    assert any(x["折叠键"] == "usdc" and x["变体"] == ["USDC", "usdc"] for x in 比较集["绕过影"])
    凭证 = 校.规范资产符号凭证(["USDC", "usdc", "USDT"])
    assert 凭证.startswith("ASSET-")
    # 凭证大小写敏感：改一个大小写凭证就变
    assert 凭证 != 校.规范资产符号凭证(["USDC", "USDT"])


def test_半修只改提示仍判定绕过():
    比较 = 校.资产粉饰("USDC", "usdc")
    assert 比较["绕过影"] is True
    assert 比较["相符灯"] != "绿"
    assert 比较["轨道"] == "大小写绕过影"
    # 相符恒绿不受"文案"影响
    assert 校.资产粉饰("USDC", "USDC")["轨道"] == "相符"


@pytest.mark.asyncio
async def test_半修页灯不假绿(app_client):
    client = await app_client()
    try:
        await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
        # 先造一条大小写绕过脏数据（直接写库模拟历史脏账）
        import app.db as db

        conn = db.连接()
        try:
            conn.execute(
                "INSERT INTO 铸入账(编号, 锁定编号, 目标交易哈希, 金额, 资产符号, 状态, 铸入于, 备注)"
                " VALUES (?,?,?,?,?,?,?,?)",
                ("MN-DIRTY01", "LK-1002", "0xdirtycasefold0000000000000000000001", 250.5, "usdc", "已铸入", "2026-11-29 00:00:00", "脏账"),
            )
            conn.commit()
        finally:
            conn.close()
        board = await (await client.get("/api/casefold/看板")).json()
        assert board["panel_chip"] != "资产已亮", board
        assert board["绕过影"], board
        assert board["aligned"] is False, board

        audit = await (await client.get("/api/casefold/审计")).json()
        assert audit["half"]["aligned"] is False, audit["half"]
        assert audit["half"]["半修仍绕过"] is True
        # 联查分轨：core/cutover/dual 三个口都存在且不合并
        assert audit["轨道分列"] == ["core", "cutover", "dual"]
        assert audit["dual"]["双写两轨"]["两轨分列"] is True
    finally:
        await client.close()
