from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.models.project import Project


@dataclass(frozen=True)
class WorkflowStep:
    """One named, self-contained stage of the pipeline.

    ``run`` takes a project id and returns the updated project. Wrapping each stage
    as a value (name + operation) is what lets the engine treat the pipeline as
    reorderable, loggable data rather than hardcoded control flow.
    """

    name: str
    run: Callable[[str], Awaitable[Project]]
