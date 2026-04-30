from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class TaskItem:
    title: str
    goal: str
    owner: str
    outputs: list[str]


@dataclass
class FileProfile:
    path: str
    language: str
    symbols: list[str]
    keyword_hits: list[str]
    reason: str
    score: int = 0


@dataclass
class ChangeRecommendation:
    path: str
    summary: str
    rationale: str
    suggested_actions: list[str]


@dataclass
class TestCase:
    name: str
    level: str
    steps: list[str]
    expected: str


@dataclass
class ReviewNote:
    title: str
    severity: str
    detail: str


@dataclass
class WorkflowArtifact:
    mode: str
    requirement_summary: str
    success_metrics: list[str]
    tasks: list[TaskItem] = field(default_factory=list)
    target_files: list[FileProfile] = field(default_factory=list)
    change_recommendations: list[ChangeRecommendation] = field(default_factory=list)
    test_plan: list[TestCase] = field(default_factory=list)
    review_notes: list[ReviewNote] = field(default_factory=list)
    markdown_report_path: Path | None = None
    json_report_path: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["markdown_report_path"] = (
            str(self.markdown_report_path) if self.markdown_report_path else None
        )
        data["json_report_path"] = (
            str(self.json_report_path) if self.json_report_path else None
        )
        return data

    def console_summary(self) -> str:
        file_list = ", ".join(item.path for item in self.target_files[:3]) or "未定位到文件"
        task_list = " / ".join(item.title for item in self.tasks[:3]) or "未生成任务"
        return (
            f"需求摘要: {self.requirement_summary}\n"
            f"核心任务: {task_list}\n"
            f"重点文件: {file_list}\n"
            f"测试用例数: {len(self.test_plan)}\n"
            f"风险项数: {len(self.review_notes)}"
        )
