from typing import Any
from uuid import uuid4

from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.graph.state import CompiledStateGraph

from .brandvoice import with_brand_voice
from .errors import PipelineError
from .gates import PUBLISH_DECISIONS
from .prompts import (
    FACT_CHECKER_DESCRIPTION,
    PUBLISH_APPROVAL_DESCRIPTION,
    PUBLISH_SYSTEM,
    QA_SYSTEM,
    RESEARCH_SYSTEM,
    STYLE_EDITOR_DESCRIPTION,
    STYLE_EDITOR_SYSTEM,
)
from .subagents import build_fact_checker
from .text import as_text
from .tools import make_read_brief


def ask_agent(agent: CompiledStateGraph[Any, Any, Any, Any], prompt: str) -> str:
    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]},
        {"configurable": {"thread_id": uuid4().hex}},
    )
    messages = result.get("messages") or []
    if not messages:
        raise PipelineError("Agent tidak mengembalikan pesan.")
    return as_text(messages[-1].content)


def build_research_agent(
    *,
    model: BaseChatModel,
    fact_checker_model: BaseChatModel,
    brief: str,
    brand_voice: str,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    return create_deep_agent(
        model=model,
        tools=[make_read_brief(brief)],
        system_prompt=with_brand_voice(RESEARCH_SYSTEM, brand_voice),
        subagents=[
            {
                "name": "fact_checker",
                "description": FACT_CHECKER_DESCRIPTION,
                "runnable": build_fact_checker(fact_checker_model),
            }
        ],
    )


def build_qa_agent(
    *,
    model: BaseChatModel,
    fact_checker_model: BaseChatModel,
    style_editor_model: BaseChatModel,
    brand_voice: str,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    return create_deep_agent(
        model=model,
        tools=[],
        system_prompt=with_brand_voice(QA_SYSTEM, brand_voice),
        subagents=[
            {
                "name": "fact_checker",
                "description": FACT_CHECKER_DESCRIPTION,
                "runnable": build_fact_checker(fact_checker_model),
            },
            {
                "name": "style_editor",
                "description": STYLE_EDITOR_DESCRIPTION,
                "system_prompt": with_brand_voice(STYLE_EDITOR_SYSTEM, brand_voice),
                "model": style_editor_model,
                "tools": [],
            },
        ],
    )


def build_publish_agent(
    *, model: BaseChatModel, tool: BaseTool
) -> CompiledStateGraph[Any, Any, Any, Any]:
    return create_agent(
        model=model,
        tools=[tool],
        system_prompt=PUBLISH_SYSTEM,
        middleware=[
            HumanInTheLoopMiddleware(
                {
                    "publish_episode": {
                        "allowed_decisions": list(PUBLISH_DECISIONS),
                        "description": PUBLISH_APPROVAL_DESCRIPTION,
                    }
                }
            )
        ],
    )
