from typing import Protocol

from app.agent.planner import plan_next
from app.core.logger import logger
from app.exceptions import AgentError, ProjectNotFoundError
from app.models.project import Project
from app.workflow.step import WorkflowStep


class SupportsPipeline(Protocol):
    """The slice of VideoService the agent needs — declared structurally so the
    agent depends on a capability, not the concrete service class."""

    def pipeline(self) -> list[WorkflowStep]:
        ...

    async def get_project(self, project_id: str) -> Project | None:
        ...


class Agent:
    """A planning loop: observe state → decide the next step → act → repeat.

    Unlike the linear Workflow, the Agent re-reads the project each turn and asks
    the planner what to do next, so it resumes partial work and retries a failing
    step a bounded number of times. ``max_iterations`` guards against a planner that
    never converges.
    """

    def __init__(
        self,
        service: SupportsPipeline,
        max_retries: int = 1,
        max_iterations: int = 50,
    ) -> None:
        self._service = service
        self._max_retries = max_retries
        self._max_iterations = max_iterations

    async def run(self, project_id: str) -> Project:
        steps = {step.name: step for step in self._service.pipeline()}

        for _ in range(self._max_iterations):
            project = await self._service.get_project(project_id)
            if project is None:
                raise ProjectNotFoundError(project_id)

            next_step = plan_next(project)
            if next_step is None:
                return project

            logger.info(
                "agent[%s] state=%s -> next=%s",
                project_id,
                project.status.value,
                next_step,
            )
            await self._run_with_retry(steps[next_step], project_id)

        raise AgentError(f"agent did not converge for project {project_id!r}")

    async def _run_with_retry(self, step: WorkflowStep, project_id: str) -> None:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                await step.run(project_id)
                return
            except ProjectNotFoundError:
                raise  # not transient — no point retrying
            except Exception as error:  # noqa: BLE001 — bounded, logged, re-raised
                last_error = error
                logger.warning(
                    "agent step '%s' failed (attempt %d/%d): %s",
                    step.name,
                    attempt + 1,
                    self._max_retries + 1,
                    error,
                )
        assert last_error is not None
        raise last_error
