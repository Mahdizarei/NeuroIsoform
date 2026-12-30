"""Alternative prerequisite-stage dependency models."""

from dataclasses import dataclass
from enum import StrEnum


class DependencyMode(StrEnum):
    """Logic used to evaluate a group of prerequisite stages."""

    ANY = "any"
    ALL = "all"


@dataclass(frozen=True, slots=True)
class DependencyGroup:
    """A group of prerequisite stages evaluated using ANY or ALL logic."""

    name: str
    stage_ids: tuple[str, ...]
    mode: DependencyMode = DependencyMode.ALL

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Dependency group name must not be empty")
        if not self.stage_ids:
            raise ValueError("Dependency group must contain stage IDs")
        if any(not item.strip() for item in self.stage_ids):
            raise ValueError("Dependency stage IDs must not be empty")
        if len(set(self.stage_ids)) != len(self.stage_ids):
            raise ValueError("Dependency stage IDs must be unique")


@dataclass(frozen=True, slots=True)
class StageDependencies:
    """Conjunction of prerequisite groups for a workflow stage."""

    groups: tuple[DependencyGroup, ...]

    def __post_init__(self) -> None:
        names = [item.name for item in self.groups]
        if len(names) != len(set(names)):
            raise ValueError("Dependency group names must be unique")
