from pathlib import Path

from codescope.workflow import DevAutomationWorkflow


def test_rule_mode_workflow_generates_reports() -> None:
    root = Path(__file__).resolve().parents[1]
    workflow = DevAutomationWorkflow(mode="rule")
    result = workflow.run(
        repo_path=root / "sample_repo",
        requirement_path=root / "sample_requirement.md",
        output_dir=root / "artifacts_test",
    )

    assert result.mode == "rule"
    assert result.markdown_report_path and result.markdown_report_path.exists()
    assert result.json_report_path and result.json_report_path.exists()
    assert any("order_service.py" in profile.path for profile in result.target_files)
    assert len(result.test_plan) >= 3
