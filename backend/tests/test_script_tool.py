import pytest

from app.exceptions import ScriptGenerationError
from app.providers.llm.fake import FakeLLMProvider
from app.tools.script_tool import ScriptTool

VALID_JSON = """
{
  "title": "Mount Everest",
  "total_duration_seconds": 30,
  "scenes": [
    {
      "description": "Sunrise over the summit",
      "narration": "At the roof of the world, dawn breaks over Everest.",
      "keywords": ["everest", "sunrise", "himalaya"],
      "duration_seconds": 15
    },
    {
      "description": "Climbers on the ridge",
      "narration": "Few dare the final ascent.",
      "keywords": ["climbers", "mountaineering"],
      "duration_seconds": 15
    }
  ]
}
"""


async def test_parses_clean_json():
    tool = ScriptTool(FakeLLMProvider([VALID_JSON]))

    script = await tool.generate("A 30-second documentary about Mount Everest.")

    assert script.title == "Mount Everest"
    assert len(script.scenes) == 2
    assert script.scenes[0].keywords[0] == "everest"


async def test_parses_json_wrapped_in_fences_and_preamble():
    messy = f"Sure! Here is your script:\n```json\n{VALID_JSON}\n```\nHope that helps!"
    tool = ScriptTool(FakeLLMProvider([messy]))

    script = await tool.generate("Everest")

    assert script.total_duration_seconds == 30


async def test_retries_once_then_succeeds():
    fake = FakeLLMProvider(["not json at all", VALID_JSON])
    tool = ScriptTool(fake)

    script = await tool.generate("Everest")

    assert script.title == "Mount Everest"
    assert len(fake.calls) == 2
    # The correction prompt must carry the previous failure back to the model.
    assert "invalid" in fake.calls[1]["user"].lower()


async def test_gives_up_after_max_attempts():
    tool = ScriptTool(FakeLLMProvider(["garbage"]), max_attempts=2)

    with pytest.raises(ScriptGenerationError):
        await tool.generate("Everest")


async def test_rejects_schema_violation_zero_duration():
    bad = """
    {"title": "x", "total_duration_seconds": 10,
     "scenes": [{"description": "d", "narration": "n",
                 "keywords": ["k"], "duration_seconds": 0}]}
    """
    tool = ScriptTool(FakeLLMProvider([bad]), max_attempts=1)

    with pytest.raises(ScriptGenerationError):
        await tool.generate("Everest")
