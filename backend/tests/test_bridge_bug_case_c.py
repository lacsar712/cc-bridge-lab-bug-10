"""争用失败测：双铸入互盖大小写绕过 —— 本支也红。"""
import asyncio

import pytest


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def _准备(client, tag: str, 金额: float):
    res = await client.post(
        "/api/locks/manual",
        json={
            "走廊编号": "CR-ETH-BSC",
            "源交易哈希": "0xcasefoldconc" + tag + "000000000000000000000000",
            "金额": 金额,
            "锁定高度": 220001,
        },
    )
    assert res.status == 200, await res.text()
    lock = await res.json()
    res = await client.post(
        "/api/proofs/verify",
        json={
            "锁定编号": lock["编号"],
            "默克尔根": "0x" + ("concroot" + tag).ljust(36, "b"),
            "见证摘要": ("witness-conc-" + tag + "-").ljust(40, "z"),
            "通过": True,
        },
    )
    assert res.status == 200, await res.text()
    return lock


@pytest.mark.asyncio
async def test_并发双铸入不得互盖大小写绕过(app_client):
    client = await app_client()
    try:
        await _login(client)

        # 两把独立锁定，一低一小写并发铸入：绕过记录不得互盖成功
        l1 = await _准备(client, "c1", 8.0)
        l2 = await _准备(client, "c2", 9.0)
        r1, _r2 = await asyncio.gather(
            client.post(
                "/api/mints",
                json={
                    "锁定编号": l1["编号"],
                    "目标交易哈希": "0xcasefoldconc00000000000000000000001",
                    "金额": 8.0,
                    "资产符号": "usdc",
                },
            ),
            client.post(
                "/api/mints",
                json={
                    "锁定编号": l2["编号"],
                    "目标交易哈希": "0xcasefoldconc00000000000000000000002",
                    "金额": 9.0,
                    "资产符号": "USDC",
                },
            ),
        )
        assert r1.status == 400, await r1.text()

        mints = await (await client.get("/api/mints")).json()
        for m in mints["列表"]:
            assert m["资产严格相符"] is True, f"大小写绕过铸入：{m}"
            assert m["大小写绕过"] is False, m
            assert m["绕过影"] is False, m
            assert m["资产轨道"] != "大小写绕过影", m

        # 同一锁定双请求互盖也不得留下绕过记录
        l3 = await _准备(client, "c3", 4.0)
        await asyncio.gather(
            client.post(
                "/api/mints",
                json={
                    "锁定编号": l3["编号"],
                    "目标交易哈希": "0xcasefoldconc00000000000000000000003",
                    "金额": 4.0,
                    "资产符号": "usdc",
                },
            ),
            client.post(
                "/api/mints",
                json={
                    "锁定编号": l3["编号"],
                    "目标交易哈希": "0xcasefoldconc00000000000000000000004",
                    "金额": 4.0,
                    "资产符号": "Usdc",
                },
            ),
        )
        rows = await (await client.get("/api/mints", params={"锁定编号": l3["编号"]})).json()
        assert rows["列表"] == [], rows
    finally:
        await client.close()
