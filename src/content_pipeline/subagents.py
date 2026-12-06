import json
from collections.abc import Callable
from typing import Annotated, Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.graph.state import CompiledStateGraph

from .prompts import CLASSIFY_SYSTEM, EXTRACT_SYSTEM
from .state import CLAIM_STATUSES
from .text import as_text


class FactCheckState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def _parse_verdicts(content: object) -> list[dict[str, Any]] | None:
    try:
        data = json.loads(as_text(content))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list) or not data:
        return None

    verdicts: list[dict[str, Any]] = []
    for item in data:
        if isinstance(item, dict) and item.get("status") in CLAIM_STATUSES:
            verdicts.append(
                {
                    "claim": str(item.get("claim", "")),
                    "status": item["status"],
                    "note": str(item.get("note", "")),
                }
            )
        elif isinstance(item, dict):
            verdicts.append(
                {
                    "claim": str(item.get("claim", "")),
                    "status": "perlu_verifikasi",
                    "note": str(item.get("note", "")),
                }
            )
        else:
            verdicts.append(
                {
                    "claim": as_text(item),
                    "status": "perlu_verifikasi",
                    "note": "Butir verdict tidak dikenali.",
                }
            )
    return verdicts


def _extract_node(
    model: BaseChatModel,
) -> Callable[[FactCheckState], dict[str, Any]]:
    def extract(state: FactCheckState) -> dict[str, Any]:
        response = model.invoke([SystemMessage(EXTRACT_SYSTEM), *state["messages"]])
        return {"messages": [response]}

    return extract


def _classify_node(
    model: BaseChatModel,
) -> Callable[[FactCheckState], dict[str, Any]]:
    def classify(state: FactCheckState) -> dict[str, Any]:
        response = model.invoke([SystemMessage(CLASSIFY_SYSTEM), *state["messages"]])
        verdicts = _parse_verdicts(response.content)
        if verdicts is None:
            verdicts = [
                {
                    "claim": as_text(state["messages"][-1].content),
                    "status": "perlu_verifikasi",
                    "note": "Verdict dari model tidak bisa diparse.",
                }
            ]
        return {"messages": [AIMessage(content=json.dumps(verdicts, ensure_ascii=False))]}

    return classify


def build_fact_checker(
    model: BaseChatModel,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    graph = StateGraph(FactCheckState)
    graph.add_node("extract", _extract_node(model))
    graph.add_node("classify", _classify_node(model))
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "classify")
    graph.add_edge("classify", END)
    return graph.compile()
