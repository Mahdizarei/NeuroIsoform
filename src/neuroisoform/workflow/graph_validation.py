"""Validation utilities for workflow dependency graphs."""

from collections.abc import Mapping

from neuroisoform.workflow.dependencies import StageDependencies


def validate_dependency_graph(
    dependencies: Mapping[str, StageDependencies],
) -> None:
    """Validate stage references and reject circular dependencies."""
    stage_ids = set(dependencies)

    for stage_id, stage_dependencies in dependencies.items():
        if not stage_id.strip():
            raise ValueError("Workflow stage IDs must not be empty")

        for group in stage_dependencies.groups:
            for prerequisite in group.stage_ids:
                if prerequisite == stage_id:
                    raise ValueError(f"Stage '{stage_id}' cannot depend on itself")
                if prerequisite not in stage_ids:
                    raise ValueError(
                        f"Stage '{stage_id}' references unknown prerequisite '{prerequisite}'"
                    )

    visited: set[str] = set()
    active: set[str] = set()
    path: list[str] = []

    def visit(stage_id: str) -> None:
        if stage_id in active:
            cycle_start = path.index(stage_id)
            cycle = path[cycle_start:] + [stage_id]
            raise ValueError("Circular workflow dependency: " + " -> ".join(cycle))

        if stage_id in visited:
            return

        active.add(stage_id)
        path.append(stage_id)

        for group in dependencies[stage_id].groups:
            for prerequisite in group.stage_ids:
                visit(prerequisite)

        path.pop()
        active.remove(stage_id)
        visited.add(stage_id)

    for stage_id in dependencies:
        visit(stage_id)
