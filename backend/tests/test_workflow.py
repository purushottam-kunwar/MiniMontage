import pytest

from app.models.project import Project
from app.workflow.engine import Workflow
from app.workflow.step import WorkflowStep


async def test_workflow_runs_steps_in_order():
    calls: list[str] = []

    def make(name: str):
        async def run(project_id: str) -> Project:
            calls.append(name)
            return Project(id=project_id, prompt="p")

        return WorkflowStep(name, run)

    workflow = Workflow([make("a"), make("b"), make("c")])

    await workflow.run("proj-1")

    assert calls == ["a", "b", "c"]


async def test_workflow_stops_at_first_failure():
    calls: list[str] = []

    def ok(name: str):
        async def run(project_id: str) -> Project:
            calls.append(name)
            return Project(id=project_id, prompt="p")

        return WorkflowStep(name, run)

    async def boom(project_id: str) -> Project:
        calls.append("boom")
        raise RuntimeError("step failed")

    workflow = Workflow([ok("a"), WorkflowStep("boom", boom), ok("c")])

    with pytest.raises(RuntimeError):
        await workflow.run("proj-1")

    assert calls == ["a", "boom"]  # "c" never runs


def test_empty_workflow_is_rejected():
    with pytest.raises(ValueError):
        Workflow([])
