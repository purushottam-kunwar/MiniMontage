import pytest

from app.agent.agent import Agent
from app.agent.planner import plan_next
from app.exceptions import AgentError, RenderingFailedError
from app.models.project import Project
from app.models.status import ProjectStatus
from app.workflow.step import WorkflowStep


# ---- planner (pure function) -------------------------------------------------

def _project(status: ProjectStatus) -> Project:
    return Project(id="p", prompt="prompt", status=status)


def test_planner_walks_the_ready_ladder():
    assert plan_next(_project(ProjectStatus.CREATED)) == "script"
    assert plan_next(_project(ProjectStatus.SCRIPT_READY)) == "media"
    assert plan_next(_project(ProjectStatus.MEDIA_READY)) == "narration"
    assert plan_next(_project(ProjectStatus.NARRATION_READY)) == "subtitles"
    assert plan_next(_project(ProjectStatus.SUBTITLES_READY)) == "render"
    assert plan_next(_project(ProjectStatus.COMPLETED)) is None


def test_planner_resumes_interrupted_steps():
    assert plan_next(_project(ProjectStatus.NARRATING)) == "narration"
    assert plan_next(_project(ProjectStatus.RENDERING)) == "render"


def test_planner_restarts_from_failed():
    assert plan_next(_project(ProjectStatus.FAILED)) == "script"


# ---- agent loop (with a controllable service double) -------------------------

class _ServiceDouble:
    """A minimal stand-in exposing just pipeline() + get_project(), with a single
    step whose behaviour the test controls."""

    def __init__(self, step_behaviour) -> None:
        self.project = Project(id="p", prompt="x", status=ProjectStatus.CREATED)
        self._behaviour = step_behaviour
        self.attempts = 0

    async def get_project(self, project_id: str) -> Project | None:
        return self.project

    def pipeline(self) -> list[WorkflowStep]:
        async def run(project_id: str) -> Project:
            self.attempts += 1
            self._behaviour(self)  # may raise, or advance self.project
            return self.project

        return [WorkflowStep("script", run)]


async def test_agent_completes_a_simple_pipeline():
    def succeed(svc: _ServiceDouble) -> None:
        svc.project = svc.project.model_copy(update={"status": ProjectStatus.COMPLETED})

    svc = _ServiceDouble(succeed)
    result = await Agent(svc).run("p")

    assert result.status is ProjectStatus.COMPLETED
    assert svc.attempts == 1


async def test_agent_retries_a_failing_step_then_succeeds():
    def fail_once(svc: _ServiceDouble) -> None:
        if svc.attempts == 1:
            raise RenderingFailedError("transient")
        svc.project = svc.project.model_copy(update={"status": ProjectStatus.COMPLETED})

    svc = _ServiceDouble(fail_once)
    result = await Agent(svc, max_retries=1).run("p")

    assert result.status is ProjectStatus.COMPLETED
    assert svc.attempts == 2  # failed once, retried, succeeded


async def test_agent_gives_up_after_exhausting_retries():
    def always_fail(svc: _ServiceDouble) -> None:
        raise RenderingFailedError("permanent")

    svc = _ServiceDouble(always_fail)

    with pytest.raises(RenderingFailedError):
        await Agent(svc, max_retries=2).run("p")

    assert svc.attempts == 3  # initial + 2 retries


async def test_agent_guards_against_non_convergence():
    def never_advance(svc: _ServiceDouble) -> None:
        pass  # step "succeeds" but never changes status → planner loops forever

    svc = _ServiceDouble(never_advance)

    with pytest.raises(AgentError):
        await Agent(svc, max_iterations=5).run("p")
