"""第10课运行配置"""
from __future__ import annotations

import json, os
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]
CAPABILITIE_PATH = BASE_DIR / "agent_capabilities.json"
KNOWLEDGE_PATH= BASE_DIR / "knowledge"
DEFAULT_COUSRSE_ENV_PATH = BASE_DIR.parents[1] / "course.env"
PLACEHOLDER_API_KEYS = {"", "你的模型平台 Key", "your-api-key", "YOUR_API_KEY"}
DEFAULT_EMBEDDING_BASE_URL = "https://api.siliconflow.cn/v1"
DEFAULT_EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-4B"
DEFAULT_INPUT_CNY_PER_1K = 0.001
DEFAULT_OUTPUT_CNY_PER_1K = 0.002

# 第10课开始做向量找回，chunk要尽量保留一条规则的条件、结论和；例外口径
#  这不是embedding模型的固定要求，换知识库或模型后要重新验证检索颗粒度
CHUNK_SIZE = 420
CHUNK_OVERLAP= 80
TOP_K = 2
#  这个阈值来自本课程的正例、负例和边界样本的分数分布：先挡掉明显无关片段
# 再交给TOP_K收窄上下文。换模型或知识库要重新校准，0.28不是通用标准
SCORE_THRESHOLD = 0.28

def load_agent_capabilities() -> dict[str, Any]:
    """读取调试后台能力声明"""
    with CAPABILITIE_PATH.open(encoding="utf-8") as f:
        return json.load(f)

def load_course_env() -> Path | None:
    """把同一课程环境加载到课程环境变量中。"""
    env_path = Path(os.getenv("AGENT_COURSE_ENV", str(DEFAULT_COUSRSE_ENV_PATH))).expanduser()
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip("\"'")
        value = value.strip().strip("\"'")
        if key:
            os.environ[key] = value
        return env_path

def api_key_is_missing(api_key: str | None) -> bool:
    """判断API密钥是否缺失"""
    return api_key is None or api_key in PLACEHOLDER_API_KEYS
