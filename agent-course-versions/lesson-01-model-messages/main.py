"""_summary_
   第一节课只是单纯调研模型
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any

import httpx

DEFAULT_COURSE_ENV_PATH = Path(__file__).resolve().parents[1] / "course.env"
DEFAULT_USER_MESSAGE = "我在小哲电商看到有降噪耳机的活动，请问优惠能和会员券一起用吗？"
PLACEHOLDER_API_KEY = {"", "你的模型平台Key", "you-api-key", "YOUR_API_KEY"}

def load_course_env() -> Path | None:
    """读取课程共享配置"""
    env_path = Path(os.getenv("AGENT_COURSE_ENV", str(DEFAULT_COURSE_ENV_PATH))).expanduser()
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            os.environ.setdefault(key, value)
    return env_path

def build_messages(user_message: str = DEFAULT_USER_MESSAGE) -> list[dict[str, str]]:
    system_message = (
        "你是小哲电商公司的客服Agent，需要用客服礼貌语气哦回答用户问题,"
        "你不能承诺具体优惠、退款、发货、赔偿和人工处理结果"
    )
    # 模型不是接受依据散落的问题，system先理身份和边界，user再放用户真正的问题
    return [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]
    
def _api_key_is_missing(api_key: str | None) -> bool:
    return api_key is None or api_key.strip() in PLACEHOLDER_API_KEY


def call_chat_model(messages: list[dict[str, str]]) -> dict[str, Any]:
    """ 
        调用真实聊天模型，返回原始响应。
        这里不提供运行时mock。没有key就明确报错，因为要看真实模型响应而不是脚本偷偷补一句客套客服话术
    """
    load_course_env()
    api_key = os.getenv("AGENT_OPENAI_API_KEY")
    if _api_key_is_missing(api_key):
        raise RuntimeError(
            "缺少有效的agent api key。请在agent_course-version/course.env或者AGENT_COURSE_ENV配置真实的api key"
        )
    base_url = os.getenv("AGENT_OPENAI_BASE_URL", "https://api.siliconflow.cn/v1").rstrip("/")
    model = os.getenv("AGENT_OPENAI_MODEL", "Qwen/Qwen3-8B")
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json = {"model": model, "messages": messages},
            timeout=30,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError("大模型调用失败，请检查配置") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("大模型接口返回不合法JSON， 无法读取assitant message") from exc
    return payload

def extract_assitant_message(model_response: dict[str, Any]) -> str:
    """从模型响应里读取assitant message。"""
    try:
        content = model_response["choices"][0]["message"]["content"]
    except(KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("大模型响应里没有choices.message.content,无法取出assitent message") from exc
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("assitant message为空，不能作为有效客服回复")
    return content

def main() -> int:
    message = build_messages()
    try:
        model_response = call_chat_model(message)
        assitant_message = extract_assitant_message(model_response)
    except RuntimeError as exc:
        print(f"大模型调用未完成：{exc}")
        return 1
    print('小哲电商客服Ahent本地模型回复')
    print(assitant_message)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
