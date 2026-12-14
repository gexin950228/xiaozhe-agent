"""OpenAI兼容embedding客户端"""

from __future__ import annotations
from course_runtime.course_logging import log_embedding_summary

import hashlib
import json
import os
from typing import Any

import httpx

from config.settings