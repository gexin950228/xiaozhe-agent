"""第12课运行时配置"""

from __future__ import annotations

import json
import os 
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]
CAPABILITY= BASE_DIR /  "agent_capabilities.json"
KNOWLEDGE= BASE_DIR /  "knowledge"
DEFAULT_COURSE_ENV_PATH = BASE_DIR.parents[1] /  "course.env"
print(f"DEFAULT_COURSE_ENV_PATH: {DEFAULT_COURSE_ENV_PATH}")
