import re


COMMANDS = {
    "复位": "reset",
    "恢复初始姿态": "reset",
    "举右手": "raise_right_arm",
    "抬右手": "raise_right_arm",
    "挥手": "wave_right_hand",
    "右手挥手": "wave_right_hand",
}


def parse_command(text):
    """Translate supported Chinese text into a motion request."""

    if not isinstance(text, str):
        raise ValueError("指令必须是文字")

    text = text.strip()

    if not text:
        raise ValueError("指令不能为空")

    if text in COMMANDS:
        return {
            "action": COMMANDS[text],
            "params": {},
        }

    match = re.fullmatch(r"挥手([0-9]+)次", text)

    if match is not None:
        count_text = match.group(1)

        if len(count_text) > 2:
            raise ValueError("挥手次数必须在1到10之间")

        count = int(count_text)

        if not 1 <= count <= 10:
            raise ValueError("挥手次数必须在1到10之间")

        return {
            "action": "wave_right_hand",
            "params": {"count": count},
        }

    raise ValueError(
        "不支持这条指令。请使用：复位、举右手、挥手或挥手N次"
    )
