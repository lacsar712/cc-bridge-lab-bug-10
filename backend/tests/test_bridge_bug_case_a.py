"""失败测甲：大小写不同资产仍铸入成功 —— 本支先红。"""
import pytest

FIXTURE = "锁定样例_大小写资产铸入.json"


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def _proof(client, 锁定编号: str, tag: str):
    res = await client.post(
        "/api/proofs/verify",
        json={
            "锁定编号": 锁定编号,
            "默克尔根": "0x" + ("casefold" + tag).ljust(36, "a"),
            "见证摘要": ("witness-" + tag + "-").ljust(40, "z"),
            "通过": True,
        },
    )
    assert res.status == 200, await res.text()


@pytest.mark.asyncio
async def test_大小写不同资产不得铸入(app_client):
    client = await app_client()
    try:
        await _login(client)

        # 夹具键：大小写资产铸入 —— 小写条目须被严格比较跳过
        res = await client.post(
            "/api/locks/fixture",
            json={"走廊编号": "CR-ETH-BSC", "夹具名": FIXTURE},
        )
        assert res.status == 200, await res.text()
        data = await res.json()
        assert data["成功"] == 1, data
        assert any(x.get("原因") == "资产不符" for x in data["跳过"]), data

        # 走廊资产列严格比较：手工装载大小写不同资产应拒
        res = await client.post(
            "/api/locks/manual",
            json={
                "走廊编号": "CR-ETH-BSC",
                "源交易哈希": "0xcasefoldmanual0000000000000000000001",
                "金额": 3.0,
                "资产符号": "usdc",
                "锁定高度": 210201,
            },
        )
        assert res.status == 400, await res.text()

        # 取夹具装载的正常锁定补证明
        锁定编号 = data["新建"][0]
        await _proof(client, 锁定编号, "a1")

        # 失败测甲：大小写不同资产仍铸入成功 → 本支先红
        res = await client.post(
            "/api/mints",
            json={
                "锁定编号": 锁定编号,
                "目标交易哈希": "0xcasefoldmint00000000000000000000001",
                "金额": 6.0,
                "资产符号": "usdc",
            },
        )
        assert res.status == 400, "大小写不同资产不应铸入"

        # 严格同符号仍可铸
        res = await client.post(
            "/api/mints",
            json={
                "锁定编号": 锁定编号,
                "目标交易哈希": "0xcasefoldmint00000000000000000000002",
                "金额": 6.0,
                "资产符号": "USDC",
            },
        )
        assert res.status == 200, await res.text()
        row = await res.json()
        assert row["资产符号"] == "USDC"
        assert row["资产严格相符"] is True
        assert row["大小写绕过"] is False
    finally:
        await client.close()
