from deepagents import create_deep_agent
from langchain_core.language_models import BaseChatModel

from .brandvoice import with_brand_voice
from .prompts import FACT_CHECKER_DESCRIPTION, RESEARCH_SYSTEM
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
