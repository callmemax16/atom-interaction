import pytest

from atom_interaction.command_parser import parse_command


# 应接受的输入，以及对应的正确结果。
@pytest.mark.parametrize(
    "text, action, params",
    [
        ("复位", "reset", {}),
        ("恢复初始姿态", "reset", {}),
        ("举右手", "raise_right_arm", {}),
        ("抬右手", "raise_right_arm", {}),
        ("挥手", "wave_right_hand", {}),
        ("右手挥手", "wave_right_hand", {}),
        ("  举右手  ", "raise_right_arm", {}),
        ("挥手1次", "wave_right_hand", {"count": 1}),
        ("挥手3次", "wave_right_hand", {"count": 3}),
        ("挥手10次", "wave_right_hand", {"count": 10}),
    ],
)
def test_supported_commands(text, action, params):
    result = parse_command(text)
    assert result == {"action": action, "params": params}


# 应拒绝的输入；必须抛出ValueError。
@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "飞起来",
        "不要挥手",
        "不要挥手3次",
        "先举手再挥手",
        "挥手0次",
        "挥手11次",
        "挥手-1次",
        "挥手1.5次",
        "挥手三次",
        3,
        None,
    ],
)
def test_rejected_commands(text):
    with pytest.raises(ValueError):
        parse_command(text)
