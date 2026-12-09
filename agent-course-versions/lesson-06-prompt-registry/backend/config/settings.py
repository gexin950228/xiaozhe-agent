"""运行配置层，集中读取课程环境变量、能力声明和模型连接参数"""

from __future__ import annotations

import  os
import json
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = BACKEND_DIR / "agent_capabilities.json"
PROMPT_REGISTRY_PATH = BACKEND_DIR / "prompt_registry.json"
print(f"PROMPT_REGISTRY_PATH: {PROMPT_REGISTRY_PATH}")
# 课程所有lesson共享一份course.env文件,Prompt变化不带来重复的环境配置
DEFAULT_COURSE_ENV_PATH = BACKEND_DIR.parents[1] / "course.env"
print(BACKEND_DIR.parents[0], BACKEND_DIR.parents[1])

PLACEHOLDER_API_KEYS = {"", "你的模型平台 Key", "your-api-key", "YOUR_API_KEY"}
def load_agent_capabilities() -> dict[str, Any]:
    with open(CAPABILITIES_PATH, "r", encoding='utf-8') as f:
        capabilities: dict[str, Any] = json.load(f)
        return capabilities

def load_course_env() -> Path | None:
    env_path = Path(os.getenv("AGENT_COURSE_ENV", str(DEFAULT_COURSE_ENV_PATH))).expanduser()
    if not env_path.exists():
        return None

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip() 
        if not line or line.startswith("#")  or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            os.environ.setdefault(key, value)
    return env_path

def api_key_is_missing(api_key: str | None) -> bool:
    return api_key is None or api_key.strip() in PLACEHOLDER_API_KEYS