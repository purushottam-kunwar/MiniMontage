from app.core.logger import logger
from app.models.project import Project
from app.workflow.step import WorkflowStep


class Workflow:
    """Runs an ordered list of steps, stopping at the first failure.

    The engine is deliberately dumb: it knows nothing about scripts or ffmpeg, only
    how to run steps in sequence and log progress. Behaviour is entirely determined
    by the list of steps it is given, so the same engine drives any pipeline. Each
    step already persists its own result, so a failure leaves the project at the
    furthest successful stage.
    """

    def __init__(self, steps: list[WorkflowStep]) -> None:
        if not steps:
            raise ValueError("a Workflow needs at least one step")
        self._steps = steps

    async def run(self, project_id: str) -> Project:
        project: Project | None = None
        for step in self._steps:
            logger.info("workflow[%s] step '%s' starting", project_id, step.name)
            project = await step.run(project_id)
            logger.info(
                "workflow[%s] step '%s' done -> %s",
                project_id,
                step.name,
                project.status.value,
            )
        assert project is not None  # guaranteed: steps is non-empty
        return project
