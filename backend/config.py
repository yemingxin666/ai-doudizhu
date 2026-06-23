import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AIConfig:
    name: str
    api_key: str
    base_url: str
    model: str
    sdk_type: str  # "anthropic" | "openai" | "google"


@dataclass
class GameConfig:
    think_delay_min: float = 5.0
    think_delay_max: float = 10.0
    auto_start: bool = True
    hand_visible: bool = True


MODEL_REGISTRY = {
    "claude": {
        "display": "Claude",
        "api_key_env": "CLAUDE_API_KEY",
        "base_url_env": "CLAUDE_BASE_URL",
        "model_env": "CLAUDE_MODEL",
        "default_base_url": "https://api.anthropic.com",
        "default_model": "claude-sonnet-4-20250514",
        "sdk_type": "anthropic",
        "color": "#d97706",
        "letter": "C",
    },
    "gpt": {
        "display": "GPT",
        "api_key_env": "GPT_API_KEY",
        "base_url_env": "GPT_BASE_URL",
        "model_env": "GPT_MODEL",
        "default_base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o",
        "sdk_type": "openai",
        "color": "#10a37f",
        "letter": "G",
    },
    "gemini": {
        "display": "Gemini",
        "api_key_env": "GEMINI_API_KEY",
        "base_url_env": "GEMINI_BASE_URL",
        "model_env": "GEMINI_MODEL",
        "default_base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-2.5-flash",
        "sdk_type": "openai",
        "color": "#8b5cf6",
        "letter": "Ge",
    },
    "zhipu": {
        "display": "ZhiPu",
        "api_key_env": "ZHIPU_API_KEY",
        "base_url_env": "ZHIPU_BASE_URL",
        "model_env": "ZHIPU_MODEL",
        "default_base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-4",
        "sdk_type": "openai",
        "color": "#3b82f6",
        "letter": "Z",
    },
}


def get_ai_config(model_key: str) -> AIConfig:
    reg = MODEL_REGISTRY[model_key]
    return AIConfig(
        name=reg["display"],
        api_key=os.getenv(reg["api_key_env"], ""),
        base_url=os.getenv(reg["base_url_env"], reg["default_base_url"]),
        model=os.getenv(reg["model_env"], reg["default_model"]),
        sdk_type=reg["sdk_type"],
    )


def get_available_models() -> list[dict]:
    result = []
    for key, reg in MODEL_REGISTRY.items():
        api_key = os.getenv(reg["api_key_env"], "")
        result.append({
            "key": key,
            "display": reg["display"],
            "color": reg["color"],
            "letter": reg["letter"],
            "configured": bool(api_key and api_key != "sk-xxx" and api_key != "xxx" and api_key != "xxx.xxx"),
        })
    return result


def get_game_config() -> GameConfig:
    return GameConfig(
        think_delay_min=float(os.getenv("THINK_DELAY_MIN", "5")),
        think_delay_max=float(os.getenv("THINK_DELAY_MAX", "10")),
        auto_start=os.getenv("AUTO_START", "true").lower() == "true",
        hand_visible=os.getenv("HAND_VISIBLE", "true").lower() == "true",
    )
