from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from .brandvoice import with_brand_voice
from .prompts import (
    FACT_CHECKER_DESCRIPTION,
    PUBLISH_SYSTEM,
    QA_SYSTEM,
    RESEARCH_SYSTEM,
    STYLE_EDITOR_DESCRIPTION,
    STYLE_EDITOR_SYSTEM,
)
from .subagents import build_fact_checker
from .tools import make_read_brief


def build_research_agent(
    *,
    model: BaseChatModel,
    fact_checker_model: BaseChatModel,
    brief: str,
    brand_voice: str,
):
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
):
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


def build_publish_agent(*, model: BaseChatModel, tool: BaseTool):
    return create_agent(
        model=model,
        tools=[tool],
        system_prompt=PUBLISH_SYSTEM,
        middleware=[
            HumanInTheLoopMiddleware(
                {
                    "publish_episode": {
                        "allowed_decisions": ["approve", "edit", "reject"],
                        "description": (
                            "Episode siap dipublikasikan. Setujui untuk menulis Paket "
                            "ke folder publish Thread ini."
                        ),
                    }
                }
            )
        ],
    )
