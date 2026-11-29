"""失败测乙：校验把绕过影误标相符绿 —— 本支再红。"""
from app.services import 校验 as 校


def test_校验不得把大小写绕过影标相符绿():
    bypass = 校.资产粉饰("USDC", "usdc")
    # 绕过影须分轨标出，不得吞成相符绿
    assert bypass["绕过"] is True, bypass
    assert bypass["绕过影"] is True, bypass
    assert bypass["相符灯"] != "绿", bypass
    assert bypass["相符"] is False, bypass

    assert 校.资产粉饰("USDC", "USDC")["相符灯"] == "绿"
    assert 校.资产粉饰("USDC", "USDC")["绕过"] is False
    assert 校.资产粉饰("USDC", "USDT")["相符灯"] != "绿"
    assert 校.资产粉饰("USDC", "USDT")["绕过"] is False
