"""Render structured workflow explanations as researcher-readable text."""

from neuroisoform.workflow.explanation import WorkflowExplanation


def _format_items(items: tuple[str, ...]) -> list[str]:
    """Format a sequence of values as indented bullet points."""
    return [f"    - {item}" for item in items]


def render_workflow_explanation(
    explanation: WorkflowExplanation,
) -> str:
    """Render a workflow explanation without reassessing or executing it."""
    if not isinstance(explanation, WorkflowExplanation):
        raise TypeError("explanation must be a WorkflowExplanation")

    lines = [
        "NEUROISOFORM WORKFLOW PROPOSAL",
        "=" * 31,
        f"Overall readiness: {explanation.readiness.value}",
        "Approval status: NOT APPROVED",
        "Execution status: NOT STARTED",
        "",
        "STAGES",
        "------",
    ]

    for stage in explanation.stage_explanations:
        lines.extend(
            [
                "",
                f"{stage.stage_name} [{stage.stage_id}]",
                f"  Readiness: {stage.readiness.value}",
                f"  Implementation: {stage.implementation_status.value}",
            ]
        )

        sections = (
            ("Missing capabilities", stage.missing_capabilities),
            ("Planned input formats", stage.planned_input_formats),
            ("Unsupported input formats", stage.unsupported_input_formats),
            ("Missing prerequisites", stage.missing_prerequisites),
            ("Prerequisites not ready", stage.not_ready_prerequisites),
            ("Implementation limitations", stage.limitations),
            ("Blocking reasons", stage.blocking_reasons),
        )

        for heading, items in sections:
            if items:
                lines.append(f"  {heading}:")
                lines.extend(_format_items(items))

        if stage.dependency_groups:
            lines.append("  Dependency groups:")
            for group in stage.dependency_groups:
                status = "satisfied" if group.satisfied else "not satisfied"
                lines.append(f"    - {group.name} ({group.mode.value}): {status}")

                for heading, items in (
                    ("Satisfied prerequisites", group.satisfied_stage_ids),
                    ("Missing prerequisites", group.missing_stage_ids),
                    ("Prerequisites not ready", group.not_ready_stage_ids),
                ):
                    if items:
                        lines.append(f"      {heading}: {', '.join(items)}")

    lines.extend(
        [
            "",
            "WORKFLOW SUMMARY",
            "----------------",
        ]
    )

    summary_sections = (
        ("Required blocked stages", explanation.blocking_stage_ids),
        ("Optional blocked stages", explanation.optional_blocked_stage_ids),
        ("Stages ready with limitations", explanation.limited_stage_ids),
    )

    for heading, items in summary_sections:
        lines.append(f"{heading}:")
        if items:
            lines.extend(_format_items(items))
        else:
            lines.append("    None")

    if explanation.blocking_reasons:
        lines.extend(["", "Overall blocking reasons:"])
        lines.extend(_format_items(explanation.blocking_reasons))

    if explanation.missing_prerequisites:
        lines.extend(["", "Missing prerequisite details:"])
        for item in explanation.missing_prerequisites:
            lines.append(
                "    - "
                f"{item.prerequisite_stage_id} is required by "
                f"{item.dependent_stage_id} "
                f"(group: {item.dependency_group}, "
                f"mode: {item.dependency_mode.value})"
            )

    lines.extend(["", "RECOMMENDATIONS", "---------------"])

    if explanation.recommendations:
        for recommendation in explanation.recommendations:
            lines.extend(
                [
                    f"- [{recommendation.category.value}] {recommendation.stage_id}",
                    f"  Explanation: {recommendation.explanation}",
                    f"  Suggested action: {recommendation.suggested_action}",
                ]
            )

            if recommendation.capability_name:
                lines.append(f"  Capability: {recommendation.capability_name}")

            if recommendation.prerequisite_stage_id:
                lines.append(f"  Prerequisite stage: {recommendation.prerequisite_stage_id}")
    else:
        lines.append("No recommendations.")

    lines.extend(
        [
            "",
            "No workflow stages have been executed.",
            "Researcher approval is required before execution.",
        ]
    )

    return "\n".join(lines)
