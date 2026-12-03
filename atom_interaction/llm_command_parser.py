import json
import requests


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "qwen2.5:3b"

NEGATIVE_MARKERS = (
    "不要",
    "别",
    "不许",
    "禁止",
    "停止",
)

ACTION_KEYWORD_GROUPS = (
    ("复位", "恢复初始姿态"),
    ("举右手", "抬右手", "举起右手", "抬起右手"),
    ("挥手", "右手挥手"),
)

SYSTEM_PROMPT = """
你是机器人中文指令翻译器。
你只能翻译指令，不能解释，也不能控制机器人。

支持的动作：
复位、恢复初始姿态 -> reset
举右手、抬右手 -> raise_right_arm
挥手、右手挥手 -> wave_right_hand

如果用户指定挥手次数，把用户要求的原始整数原样放入params.count，即使超出1到10也不能自行修改。次数是否允许由后续校验器判断。
如果指令不支持、是否定指令或包含多个动作，
将action设为unsupported。
"""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {
            "type": "string",
            "enum": [
                "reset",
                "raise_right_arm",
                "wave_right_hand",
                "unsupported",
            ],
        },
        "params": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                }
            },
            "additionalProperties": False,
        },
    },
    "required": ["action", "params"],
    "additionalProperties": False,
}


def reject_unsafe_text(text):
    for marker in NEGATIVE_MARKERS:
        if marker in text:
            raise ValueError("否定指令不会执行")

    matched_actions = 0

    for keywords in ACTION_KEYWORD_GROUPS:
        for keyword in keywords:
            if keyword in text:
                matched_actions += 1
                break

    if matched_actions > 1:
        raise ValueError("一次只能执行一个动作")


def parse_llm_command(
    text,
    model=DEFAULT_MODEL,
    timeout=180,
    ollama_url=OLLAMA_URL,
):
    if not isinstance(text, str):
        raise ValueError("指令必须是文字")

    text = text.strip()

    if not text:
        raise ValueError("指令不能为空")

    reject_unsafe_text(text)

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": text,
            },
        ],
        "stream": False,
        "format": OUTPUT_SCHEMA,
        "options": {
            "temperature": 0,
            "num_ctx": 1024,
            "num_predict": 64,
        },
    }

    try:
        response = requests.post(
            ollama_url,
            json=payload,
            timeout=timeout,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise ValueError(
            f"无法调用本地Ollama：{error}"
        ) from error

    try:
        ollama_result = response.json()
        content = ollama_result["message"]["content"]
        request = json.loads(content)
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError(
            "Ollama返回的内容不是有效动作请求"
        ) from error

    if request.get("action") == "unsupported":
        raise ValueError("不支持或不能安全执行这条指令")

    return request
