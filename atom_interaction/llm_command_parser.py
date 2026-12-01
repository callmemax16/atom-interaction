import json

import requests


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """
你是机器人中文指令翻译器。
你只能翻译指令，不能解释，也不能控制机器人。

支持的动作：
复位、恢复初始姿态 -> reset
举右手、抬右手 -> raise_right_arm
挥手、右手挥手 -> wave_right_hand

如果用户指定挥手次数，把次数放入params.count。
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
                    "minimum": 1,
                    "maximum": 10,
                }
            },
            "additionalProperties": False,
        },
    },
    "required": ["action", "params"],
    "additionalProperties": False,
}


def parse_llm_command(text, model=DEFAULT_MODEL, timeout=30):
    if not isinstance(text, str):
        raise ValueError("指令必须是文字")

    text = text.strip()

    if not text:
        raise ValueError("指令不能为空")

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
        },
    }

    try:
        response = requests.post(
            OLLAMA_URL,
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
