"""运行配置层，集中读取课程环境变量，能力声明和模型连接参数"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

Backend_DIR = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = Backend_DIR / "agent_capabilities.json"
# 课程所有的lesson共享一份course.env，避免每一次课程重复配置模型key
DEFAULT_COURSE_ENV_PATH = Backend_DIR.parents[1] / "course.env"
PLACEHOLDER_API_KEYS = {"", "你模型的API_KEY", "your-api-key", "YOUR_API_KEY"}
DEFAULT_EMBEDDING_BASE_URL = "https://api.siliconflow.cn/v1"
DEFAULT_EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-4B"
DEFAULT_ECOMMERCE_BASE_URL = "http://127.0.0.1:8081"
TOP_K = 2
RETRIEVAL_SCORE_THRESHOLD = 0.2
CHAT_MODEL_TIMEOUT_SECONDS = 60
# 查询改写后仍按向量分数判断回答置信度；0.5 能挡住知识库外问题的弱相关命中。
LOW_CONFIDENCE_THRESHOLD = 0.5
NORMALIZATION_RULES: list[tuple[str, str, str]] = [
    ("那个", "", "去掉缺少上下文的指代词“那个”"),
    ("这个", "", "去掉缺少上下文的指代词“这个”"),
    ("那款", "", "去掉缺少上下文的指代词“那款”"),
    ("这款", "", "去掉缺少上下文的指代词“这款”"),
    ("耳麦", "耳机", "把用户口语“耳麦”对齐为知识库常用词“耳机”"),
    ("叠券", "叠加 优惠券", "把用户口语“叠券”展开为“叠加 优惠券”"),
    ("会员券", "优惠券", "把“会员券”归一到知识库里的“优惠券”"),
    ("能叠吗", "能否 叠加 优惠券", "把省略问法“能叠吗”展开为优惠叠加问题"),
    ("促销", "活动", "把“促销”归一到活动规则用词"),
]

def load_agent_capabilities() -> dict[str, Any]:
    """读取给调试后台使用的配置，不参与 `/chat` 主流程。"""

    with CAPABILITIES_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def load_course_env() -> Path | None:
    """读取全课共享配置，让每节课不用重复声明模型 Key。"""

    env_path = Path(os.getenv("AGENT_COURSE_ENV", str(DEFAULT_COURSE_ENV_PATH))).expanduser()
    if not env_path.exists():
        return None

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
    """判断模型 Key 是否缺失或仍是课程占位值。"""

    # 占位 Key 要当成未配置处理，不能让它一路打到模型平台才失败。
    return api_key is None or api_key.strip() in PLACEHOLDER_API_KEYS
