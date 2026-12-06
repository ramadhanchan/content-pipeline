from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from content_pipeline.context import Section
from content_pipeline.nodes.cover import COVER_STAGE
from content_pipeline.nodes.hooks import HOOKS_STAGE
from content_pipeline.nodes.outline import OUTLINE_STAGE
from content_pipeline.nodes.script import SCRIPT_STAGE
from content_pipeline.nodes.seo import SEO_STAGE
from content_pipeline.stages import Stage, make_stage_node


class FakeModel:
    def __init__(self, content):
        self.content = content
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        return AIMessage(content=self.content)


def test_stage_node_assembles_the_prompt_and_delegates():
    model = FakeModel("jawaban")
    captured = {}

    def update(content, state):
        captured["content"] = content
        captured["state"] = state
        return {"result": content}

    stage = Stage(
        name="demo",
        system_prompt="SISTEM",
        sections=(Section.ANGLE,),
        update=update,
    )
    state = {"angle": "Angle A"}

    node = make_stage_node(stage, model, "Bicara langsung.")
    assert node(state) == {"result": "jawaban"}
    assert captured == {"content": "jawaban", "state": state}

    system, human = model.calls[0]
    assert isinstance(system, SystemMessage)
    assert "SISTEM" in system.content
    assert "Bicara langsung." in system.content
    assert isinstance(human, HumanMessage)
    assert human.content == "Angle:\nAngle A"


def test_structured_stages_have_unique_names():
    names = [
        stage.name
        for stage in (
            OUTLINE_STAGE,
            SCRIPT_STAGE,
            HOOKS_STAGE,
            COVER_STAGE,
            SEO_STAGE,
        )
    ]

    assert names == ["outline", "script", "hooks", "cover", "seo"]
