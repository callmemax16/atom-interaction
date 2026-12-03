from copy import deepcopy

import pytest
from atom_interaction.validator import MotionValidator


# 每次测试都重新创建一份配置，避免各项测试互相影响。
@pytest.fixture
def configs():
    limits = {
        "joints": {
            "right_elbow_pitch_joint": {
                "lower": -0.87,
                "upper": 3.14,
                "zero": 0.0,
            }
        }
    }

    motions = {
        "actions": {
            "raise_right_arm": {
                "repeat": 1,
                "reset_after": True,
                "points": [
                    {
                        "duration": 3.0,
                        "joints": {
                            "right_elbow_pitch_joint": -0.6,
                        },
                    }
                ],
            }
        }
    }

    return limits, motions


def test_valid_motion(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    result = validator.validate("raise_right_arm")

    assert result == motions["actions"]["raise_right_arm"]


def test_unknown_motion(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    # 故意请求不存在的动作，预期报错，并说明“未知动作”。
    with pytest.raises(ValueError, match="未知动作"):
        validator.validate("fly")


def test_busy_rejects_motion(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    # 动作本身合法，但处于忙碌状态，仍然应该拒绝。
    with pytest.raises(ValueError, match="当前已有动作正在执行"):
        validator.validate("raise_right_arm", is_busy=True)


@pytest.mark.parametrize("bad_repeat", [0, 11, 1.5, True])
def test_invalid_repeat(configs, bad_repeat):
    limits, motions = configs

    # 将合法配置中的次数，改成这次要测试的错误值。
    motions["actions"]["raise_right_arm"]["repeat"] = bad_repeat

    validator = MotionValidator(limits, motions)

    with pytest.raises(ValueError, match="repeat"):
        validator.validate("raise_right_arm")


@pytest.mark.parametrize("bad_offset", [-0.88, 3.15])
def test_joint_out_of_limits(configs, bad_offset):
    limits, motions = configs

    joints = motions["actions"]["raise_right_arm"]["points"][0]["joints"]
    joints["right_elbow_pitch_joint"] = bad_offset

    validator = MotionValidator(limits, motions)

    with pytest.raises(ValueError, match="超出限位"):
        validator.validate("raise_right_arm")


@pytest.mark.parametrize(
    "bad_joint_name, expected_message",
    [
        ("unknown_joint", "未知关节"),
        ("right_wrist_yaw_joint", "使用了 wrist"),
    ],
)
def test_invalid_joint_name(configs, bad_joint_name, expected_message):
    limits, motions = configs

    point = motions["actions"]["raise_right_arm"]["points"][0]
    point["joints"] = {bad_joint_name: 0.0}

    validator = MotionValidator(limits, motions)

    with pytest.raises(ValueError, match=expected_message):
        validator.validate("raise_right_arm")


@pytest.mark.parametrize("bad_duration", [0, -1, "3", True])
def test_invalid_duration(configs, bad_duration):
    limits, motions = configs
    point = motions["actions"]["raise_right_arm"]["points"][0]
    point["duration"] = bad_duration

    validator = MotionValidator(limits, motions)

    with pytest.raises(ValueError, match="duration"):
        validator.validate("raise_right_arm")


@pytest.mark.parametrize("valid_offset", [-0.87, 3.14])
def test_joint_at_limits(configs, valid_offset):
    limits, motions = configs

    point = motions["actions"]["raise_right_arm"]["points"][0]
    point["joints"]["right_elbow_pitch_joint"] = valid_offset

    validator = MotionValidator(limits, motions)
    result = validator.validate("raise_right_arm")

    assert result == motions["actions"]["raise_right_arm"]


def test_result_does_not_change_original(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    result = validator.validate("raise_right_arm")

    # 修改返回的动作。
    result["repeat"] = 3
    result["points"][0]["joints"]["right_elbow_pitch_joint"] = 0.5

    # 原始配置应该保持不变。
    original = motions["actions"]["raise_right_arm"]
    assert original["repeat"] == 1
    assert original["points"][0]["joints"]["right_elbow_pitch_joint"] == -0.6


def add_wave_motion(motions):
    wave = deepcopy(
        motions["actions"]["raise_right_arm"]
    )
    wave["repeat"] = 3
    motions["actions"]["wave_right_hand"] = wave


def test_request_without_count_uses_default_repeat(configs):
    limits, motions = configs
    add_wave_motion(motions)
    validator = MotionValidator(limits, motions)

    request = {
        "action": "wave_right_hand",
        "params": {},
    }

    result = validator.validate(request)

    assert result["repeat"] == 3


def test_request_count_overrides_copy_only(configs):
    limits, motions = configs
    add_wave_motion(motions)
    validator = MotionValidator(limits, motions)

    request = {
        "action": "wave_right_hand",
        "params": {
            "count": 2,
        },
    }

    result = validator.validate(request)

    assert result["repeat"] == 2
    assert motions["actions"]["wave_right_hand"]["repeat"] == 3


@pytest.mark.parametrize(
    "bad_count",
    [0, 11, "2", 1.5, True],
)
def test_request_rejects_invalid_count(configs, bad_count):
    limits, motions = configs
    add_wave_motion(motions)
    validator = MotionValidator(limits, motions)

    request = {
        "action": "wave_right_hand",
        "params": {
            "count": bad_count,
        },
    }

    with pytest.raises(ValueError, match="repeat"):
        validator.validate(request)


def test_request_rejects_unknown_parameter(configs):
    limits, motions = configs
    add_wave_motion(motions)
    validator = MotionValidator(limits, motions)

    request = {
        "action": "wave_right_hand",
        "params": {
            "speed": 2,
        },
    }

    with pytest.raises(ValueError, match="未知参数"):
        validator.validate(request)


def test_request_rejects_count_for_other_action(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    request = {
        "action": "raise_right_arm",
        "params": {
            "count": 2,
        },
    }

    with pytest.raises(ValueError, match="只允许"):
        validator.validate(request)


def test_request_rejects_unknown_top_level_field(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    request = {
        "action": "raise_right_arm",
        "params": {},
        "speed": 2,
    }

    with pytest.raises(ValueError, match="未知请求字段"):
        validator.validate(request)


def test_request_rejects_non_dict_params(configs):
    limits, motions = configs
    validator = MotionValidator(limits, motions)

    request = {
        "action": "raise_right_arm",
        "params": [],
    }

    with pytest.raises(ValueError, match="params 必须是字典"):
        validator.validate(request)
