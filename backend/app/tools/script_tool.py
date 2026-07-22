from pydantic import ValidationError

from app.exceptions import ScriptGenerationError
from app.providers.llm.base import LLMProvider
from app.models.script import Script

_SYSTEM_PROMPT = (
    "You are a documentary script writer. Given a topic, produce a short narrated "
    "video script as STRICT JSON and nothing else — no prose, no markdown fences.\n"
    "Schema:\n"
    '{"title": str, "total_duration_seconds": number, '
    '"scenes": [{"description": str, "narration": str, '
    '"keywords": [str, ...], "duration_seconds": number}]}\n'
    "Each scene duration must be > 0 and <= 60. Include at least one scene, and at "
    "least one keyword per scene. total_duration_seconds should roughly equal the "
    "sum of scene durations.\n"
    "Keywords are used to search stock-photo sites, so they must be CONCRETE, "
    "VISUAL search terms that name the subject — e.g. for a video about Mount "
    'Everest use ["Mount Everest summit", "Everest climbers", "Himalayas peak"], '
    'never abstract words like ["adventure", "challenge", "success"].'
)


class ScriptTool:
    """Turns a free-text prompt into a validated Script.

    The provider only returns text; the reliability engineering lives here:
      1. instruct the model to emit strict JSON,
      2. tolerantly extract the JSON object from whatever it actually returns,
      3. validate it against the Script schema,
      4. on failure, retry ONCE with the validation error fed back as a correction,
      5. give up loudly rather than return a half-valid script.
    A bounded retry (not an unbounded loop) keeps latency and cost predictable.
    """

    def __init__(self, llm: LLMProvider, max_attempts: int = 2) -> None:
        self._llm = llm
        self._max_attempts = max_attempts

    async def generate(self, prompt: str) -> Script:
        user_message = f"Topic: {prompt}"
        last_error = ""

        for _ in range(self._max_attempts):
            raw = await self._llm.complete(system=_SYSTEM_PROMPT, user=user_message)
            try:
                return Script.model_validate_json(_extract_json(raw))
            except (ValueError, ValidationError) as error:
                last_error = str(error)
                user_message = (
                    f"Topic: {prompt}\n\n"
                    f"Your previous reply was invalid: {last_error}\n"
                    "Return ONLY corrected strict JSON matching the schema."
                )

        raise ScriptGenerationError(
            f"LLM failed to produce a valid Script after {self._max_attempts} attempts. "
            f"Last error: {last_error}"
        )


def _extract_json(text: str) -> str:
    """Pull the first balanced JSON object out of a model reply.

    Models wrap JSON in ```json fences, add greetings, or trail with commentary.
    We scan for the first '{' and return through its matching '}', ignoring braces
    inside strings. Raises ValueError if no balanced object is present.
    """
    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object found in model output")

    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]

    raise ValueError("unbalanced JSON object in model output")
