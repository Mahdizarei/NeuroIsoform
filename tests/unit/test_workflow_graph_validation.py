"""Tests for workflow dependency graph validation."""

import pytest

from neuroisoform.workflow.dependencies import (
    DependencyGroup,
    DependencyMode,
    StageDependencies,
)
from neuroisoform.workflow.graph_validation import validate_dependency_graph


def test_valid_linear_dependency_graph():
    graph = {
        "input": StageDependencies(()),
        "alignment": StageDependencies((DependencyGroup("input", ("input",)),)),
        "analysis": StageDependencies((DependencyGroup("alignment", ("alignment",)),)),
    }

    assert validate_dependency_graph(graph) is None


def test_valid_any_dependency_group():
    graph = {
        "bam_import": StageDependencies(()),
        "star_import": StageDependencies(()),
        "analysis": StageDependencies(
            (
                DependencyGroup(
                    "evidence",
                    ("bam_import", "star_import"),
                    DependencyMode.ANY,
                ),
            )
        ),
    }

    assert validate_dependency_graph(graph) is None


def test_unknown_prerequisite_is_rejected():
    graph = {
        "analysis": StageDependencies((DependencyGroup("input", ("missing_stage",)),)),
    }

    with pytest.raises(ValueError, match="unknown prerequisite"):
        validate_dependency_graph(graph)


def test_self_dependency_is_rejected():
    graph = {
        "analysis": StageDependencies((DependencyGroup("self", ("analysis",)),)),
    }

    with pytest.raises(ValueError, match="cannot depend on itself"):
        validate_dependency_graph(graph)


def test_direct_cycle_is_rejected():
    graph = {
        "first": StageDependencies((DependencyGroup("second", ("second",)),)),
        "second": StageDependencies((DependencyGroup("first", ("first",)),)),
    }

    with pytest.raises(ValueError, match="Circular workflow dependency"):
        validate_dependency_graph(graph)


def test_longer_cycle_is_rejected():
    graph = {
        "first": StageDependencies((DependencyGroup("next", ("second",)),)),
        "second": StageDependencies((DependencyGroup("next", ("third",)),)),
        "third": StageDependencies((DependencyGroup("next", ("first",)),)),
    }

    with pytest.raises(ValueError, match="Circular workflow dependency"):
        validate_dependency_graph(graph)


def test_cycle_through_any_alternative_is_rejected():
    graph = {
        "first": StageDependencies(
            (DependencyGroup("alternative", ("second", "third"), DependencyMode.ANY),)
        ),
        "second": StageDependencies((DependencyGroup("next", ("first",)),)),
        "third": StageDependencies(()),
    }

    with pytest.raises(ValueError, match="Circular workflow dependency"):
        validate_dependency_graph(graph)


def test_shared_prerequisite_is_valid():
    graph = {
        "input": StageDependencies(()),
        "first": StageDependencies((DependencyGroup("input", ("input",)),)),
        "second": StageDependencies((DependencyGroup("input", ("input",)),)),
        "final": StageDependencies((DependencyGroup("both", ("first", "second")),)),
    }

    assert validate_dependency_graph(graph) is None


def test_empty_graph_is_valid():
    assert validate_dependency_graph({}) is None


def test_blank_graph_stage_id_is_rejected():
    with pytest.raises(ValueError, match="stage IDs must not be empty"):
        validate_dependency_graph({" ": StageDependencies(())})
