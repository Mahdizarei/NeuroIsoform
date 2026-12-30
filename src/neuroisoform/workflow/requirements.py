"""Alternative capability requirements for workflow stages."""

from dataclasses import dataclass
from enum import StrEnum

from neuroisoform.workflow.models import Capability


class RequirementMode(StrEnum):
    ANY = "any"
    ALL = "all"


@dataclass(frozen=True, slots=True)
class RequirementGroup:
    """A group of capabilities evaluated using ANY or ALL logic."""

    name: str
    capabilities: tuple[Capability, ...]
    mode: RequirementMode = RequirementMode.ALL

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Requirement group name must not be empty")
        if not self.capabilities:
            raise ValueError("Requirement group must contain capabilities")
        names = [item.name for item in self.capabilities]
        if len(names) != len(set(names)):
            raise ValueError("Requirement group capabilities must be unique")


@dataclass(frozen=True, slots=True)
class StageRequirements:
    """Conjunction of requirement groups for a workflow stage."""

    groups: tuple[RequirementGroup, ...]

    def __post_init__(self) -> None:
        names = [item.name for item in self.groups]
        if len(names) != len(set(names)):
            raise ValueError("Requirement group names must be unique")
