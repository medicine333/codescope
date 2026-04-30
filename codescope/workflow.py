from __future__ import annotations

import json
from pathlib import Path

from codescope.agents import (
    ChangeAdvisorAgent,
    CodeLocatorAgent,
    PlannerAgent,
    ReviewerAgent,
    TestDesignerAgent,
)
from codescope.llm import OpenAIResponsesClient
from codescope.models import WorkflowArtifact
from codescope.repo_tools import read_text, scan_repository, summarize_repository


class DevAutomationWorkflow:
    def __init__(self, mode: str = "auto") -> None:
        self.client = OpenAIResponsesClient()
        use_openai = mode == "openai" or (mode == "auto" and self.client.available)
        client = self.client if use_openai else None
        self.mode = "openai" if use_openai else "rule"
        self.planner = PlannerAgent(client)
        self.locator = CodeLocatorAgent(client)
        self.advisor = ChangeAdvisorAgent(client)
        self.tester = TestDesignerAgent(client)
        self.reviewer = ReviewerAgent(client)

    def run(self, repo_path: Path, requirement_path: Path, output_dir: Path) -> WorkflowArtifact:
        if not repo_path.exists():
            raise FileNotFoundError(f"仓库路径不存在: {repo_path}")
        if not requirement_path.exists():
            raise FileNotFoundError(f"需求文件不存在: {requirement_path}")

        requirement_text = read_text(requirement_path)
        entries = scan_repository(repo_path)
        repo_summary = summarize_repository(entries)

        summary, success_metrics, tasks = self.planner.run(requirement_text, repo_summary)
        target_files = self.locator.run(requirement_text, entries)
        recommendations = self.advisor.run(requirement_text, target_files, entries)
        tests = self.tester.run(requirement_text, target_files)
        review_notes = self.reviewer.run(target_files, recommendations, tests)

        artifact = WorkflowArtifact(
            mode=self.mode,
            requirement_summary=summary,
            success_metrics=success_metrics,
            tasks=tasks,
            target_files=target_files,
            change_recommendations=recommendations,
            test_plan=tests,
            review_notes=review_notes,
        )
        self._write_outputs(artifact, repo_path, requirement_path, output_dir)
        return artifact

    def _write_outputs(
        self,
        artifact: WorkflowArtifact,
        repo_path: Path,
        requirement_path: Path,
        output_dir: Path,
    ) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        artifact.markdown_report_path = output_dir / "agent_report.md"
        artifact.json_report_path = output_dir / "agent_report.json"

        artifact.markdown_report_path.write_text(
            self._render_markdown(artifact, repo_path, requirement_path),
            encoding="utf-8",
        )
        artifact.json_report_path.write_text(
            json.dumps(artifact.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _render_markdown(
        self,
        artifact: WorkflowArtifact,
        repo_path: Path,
        requirement_path: Path,
    ) -> str:
        lines: list[str] = [
            "# CodeScope 变更影响分析报告",
            "",
            f"- 运行模式: `{artifact.mode}`",
            f"- 仓库路径: `{repo_path}`",
            f"- 需求文件: `{requirement_path}`",
            "",
            "## 需求摘要",
            artifact.requirement_summary,
            "",
            "## 评估指标",
        ]
        lines.extend(f"- {item}" for item in artifact.success_metrics)
        lines.extend(["", "## 任务拆解"])
        for task in artifact.tasks:
            lines.append(f"- `{task.owner}` | {task.title}: {task.goal}")
            lines.append(f"  输出物: {', '.join(task.outputs)}")

        lines.extend(["", "## 目标文件"])
        for profile in artifact.target_files:
            symbol_text = ", ".join(profile.symbols) if profile.symbols else "无"
            hit_text = ", ".join(profile.keyword_hits) if profile.keyword_hits else "无"
            lines.append(
                f"- `{profile.path}` | score={profile.score} | symbols={symbol_text} | keywords={hit_text}"
            )

        lines.extend(["", "## 修改建议"])
        for recommendation in artifact.change_recommendations:
            lines.append(f"- `{recommendation.path}`: {recommendation.summary}")
            lines.append(f"  原因: {recommendation.rationale}")
            for action in recommendation.suggested_actions:
                lines.append(f"  - {action}")

        lines.extend(["", "## 测试计划"])
        for case in artifact.test_plan:
            lines.append(f"- `{case.level}` | {case.name}: {case.expected}")
            for step in case.steps:
                lines.append(f"  - {step}")

        lines.extend(["", "## 风险清单"])
        for note in artifact.review_notes:
            lines.append(f"- `{note.severity}` | {note.title}: {note.detail}")
        lines.append("")
        return "\n".join(lines)
