from __future__ import annotations

import inspect
import json
import logging
import logging.config
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from contextvars import ContextVar, Token
from functools import wraps
from pathlib import Path
from typing import Any

LOGGER_NAME = "xiaozhe.course"
VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}
SECRET_KEY = {"api_key", "apikey", "authorization", "password", "secret", "token", "access_token", "refresh_token", "cookie"}
PRIVATE_KEY_MARKS = ("phone", "email", "id_card", "bank_account", "bank_card_number", "bank_card", "identify_card", "address")
PRIVATE_KEYS = ("nickname", "runtime_nickname", "runtime_user_id", "user_id", "customer_id", "user_name", "bank_card")
HIDDEN_REASONING_KEYS = ("reasoning_context", "hidden_reasoning", "hidden_cot", "chain_of_thought")
VECTOR_ARRAY_KEYS = ("vector", "vectors", "embedding", "embeddings")
THIRD_PARTY_LOGGERS = ("httpx", "httpcore", "openai", "chromadb")
_LOG_CONTEXT: ContextVar[tuple[str, str]] = ContextVar("course_log_context", default=("-", "_"))
_MODEL_CALLED: ContextVar[bool] = ContextVar("course_model_called", default=False)
_TEACHING_EVENT_COUNT: ContextVar[int] = ContextVar("course_teaching_event_count", default=0)
_CURRENT_LESSON_ID = "-"
_ACCESS_LOG_ENABLED = False
_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~\-/=+]+")
_KEY = re.compile(r"[a-zA-Z0-9_]+")
_KEY_MARKS = re.compile(r"[a-zA-Z0-9_-]{8,}(?![a-zA-Z0-9_-])")
_SECRET_TOKEN = re.compile(r"(?i)(?<![A-Za-z0-9])(?:sk|ak|pk)-[A-Za-z0-9_-]{8,}")
_CREDENTIAL = re.compile(
    r"(?i)(?<![A-Za-z0-9])"
    r"((?:api[_-]?key|authorization|password|secret|access[_-]?token|"
    r"refresh[_-]?token|cookie|token)['\"]?\s*[:=]\s*)"
    r"(?:\"[^\"]*\"|'[^']*'|[^\s,，;；]+)"
)
_ADDRESS = re.compile(
    r"(?i)(?<![A-Za-z])"
    r"((?:(?:收货|联系|家庭|公司|居住|详细)?地址|address)['\"]?\s*[:：]\s*)"
    r"(?:\"[^\"\n]*\"|'[^'\n]*'|(?:(?!\s+[^\s,，;；:：]{1,8}[:：])[^\n,，;；:：]){4,80})"
)
_PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_EMAIL = re.compile(r"(?i)(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9-])")

def redact_text(value: str) -> str:
    value = _BEARER.sub("Bearer ****", value)
    value = _CREDENTIAL.sub(r"\1***", value)
    value = _SECRET_TOKEN.sub("****", value)
    value = _EMAIL.sub("***邮箱***", value)
    value = _PHONE.sub("***手机号***", value)
    value = _ADDRESS.sub(r"\1***", value)
    return value