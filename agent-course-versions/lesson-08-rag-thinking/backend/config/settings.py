"""第08课运行配置
配置集中放在这里，可以让Agent、RAG和模型客户端共享同一份路径与环境变量规则
"""

from __future__ import annotations

import json, os
from pathlib import Path
from typing import Literal, Any

BASE_DIR = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = BASE_DIR / "agent_capabilities.json"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
DEFAULT_COURSE_ENV_PATH = BASE_DIR.parents[1] / "course.env"
PLACEHOLDER_API_KEYS = {"", "你的模型平台key", "you-api-key", "YOUR_API_KEY"}
DEFAULT_INPUT_CNY_PER_1K = 0.001
DEFAULT_OUTPUT_CNY_PER_1K = 0.002
RAG_TOP_K = 2
if not os.path.exists(DEFAULT_COURSE_ENV_PATH):
    print("默认课程环境文件不存在")
    exit(1)
    
DEFAULT_COURSE_ENV_PATH = BASE_DIR.parents[1] / "course.env"
if not os.path.exists(DEFAULT_COURSE_ENV_PATH):
    print("默认课程环境文件不存在")
    exit(1)

def load_agent_capabilities() -> dict[str, Any]:
    """读取调试后台能力声明"""
    with CAPABILITIES_PATH.open("r", encoding="utf-8") as f:
        capabilities = json.load(f)
    return capabilities

def load_course_env() -> Path | None:
    env_path = Path(os.getenv("AGENT_COURSE_ENV", str(DEFAULT_COURSE_ENV_PATH))).expanduser()
    if not env_path.exists():
        print(f"课程环境文件不存在: {env_path}")
        exit(1)
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            os.environ.setdefault(key, value)
    return env_path

def api_key_is_missing(api_key: str | None) -> bool:
    return api_key is None or api_key in PLACEHOLDER_API_KEYS