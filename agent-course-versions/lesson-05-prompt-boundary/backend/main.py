from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from course_runtime.course_logging import configure_course_logging, course_access_log_enabled

configure_course_logging(Path(__file__).resolve().parent)
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agents.customer_service_agent import Lesson05Agent, classify_intent, first_matched_keywords

from api.routers import create_router

from api.schemas import ChatRequest, ChatResponse, Intent, IntentResult, ReasoningView, PolicyDocument, ContextConflict
from config.settings import load_agent_capabilities, load_course_env
from models.llm_client import call_chat_model
from prompts.loader import (
    ContextConflict,
    FULL_POLICY_DOCUMENTS,
    build_all_policy_context,
    build_full_context_messages,
    detect_context_conflicts,
    estimate_tokens,
)

agent = Lesson05Agent()

def create_app() -> FastAPI:
    app = FastAPI(title="Lesson 05 Xiaozhe Agent Prompt Boundary And Full Context")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(create_router(lambda request: agent))
    return app

app = create_app()
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=course_access_log_enabled(), log_level="info")