from __future__ import annotations

from pathlib import Path

from codescope.llm import OpenAIResponsesClient
from codescope.models import (
    ChangeRecommendation,
    FileProfile,
    ReviewNote,
    TaskItem,
    TestCase,
)
from codescope.repo_tools import RepoEntry, extract_keywords, rank_files


class PlannerAgent:
    def __init__(self, client: OpenAIResponsesClient | None = None) -> None:
        self.client = client

    def run(self, requirement_text: str, repo_summary: str) -> tuple[str, list[str], list[TaskItem]]:
        if self.client and self.client.available:
            return self._run_with_openai(requirement_text, repo_summary)
        return self._run_with_rules(requirement_text, repo_summary)

    def _run_with_openai(self, requirement_text: str, repo_summary: str) -> tuple[str, list[str], list[TaskItem]]:
        schema = {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "success_metrics": {"type": "array", "items": {"type": "string"}},
                "tasks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "goal": {"type": "string"},
                            "owner": {"type": "string"},
                            "outputs": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["title", "goal", "owner", "outputs"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["summary", "success_metrics", "tasks"],
            "additionalProperties": False,
        }
        prompt = (
            "请扮演研发自动化 Agent 的任务规划器。\n"
            "结合需求与仓库概况，输出中文 JSON。\n\n"
            f"【需求】\n{requirement_text}\n\n"
            f"【仓库概况】\n{repo_summary}\n"
        )
        data = self.client.generate_json(
            instructions="你是一名资深技术负责人，擅长拆解研发需求、识别影响面和定义验收标准。",
            prompt=prompt,
            schema_name="dev_plan",
            schema=schema,
        )
        tasks = [TaskItem(**item) for item in data["tasks"]]
        return data["summary"], data["success_metrics"], tasks

    def _run_with_rules(self, requirement_text: str, repo_summary: str) -> tuple[str, list[str], list[TaskItem]]:
        keywords = extract_keywords(requirement_text)
        keyword_text = "、".join(keywords[:6]) if keywords else "订单、支付、状态流转"
        summary = (
            f"该需求主要围绕 {keyword_text} 展开，需要先识别受影响模块，"
            "再补齐业务规则、异常分支和回归测试，以降低上线风险。"
        )
        success_metrics = [
            "明确受影响文件与接口边界",
            "拆出可并行执行的研发任务",
            "为关键主流程和异常流程补齐测试用例",
        ]
        tasks = [
            TaskItem(
                title="需求拆解",
                goal="提炼主流程、异常流程和验收口径",
                owner="PlannerAgent",
                outputs=["需求摘要", "任务列表", "验收标准"],
            ),
            TaskItem(
                title="代码定位",
                goal="定位订单、支付、库存等核心实现文件",
                owner="CodeLocatorAgent",
                outputs=["目标文件", "关键函数", "影响范围"],
            ),
            TaskItem(
                title="修改建议",
                goal="给出每个文件的改造动作和注意事项",
                owner="ChangeAdvisorAgent",
                outputs=["改造建议", "风险说明", "伪代码方向"],
            ),
            TaskItem(
                title="测试设计",
                goal="覆盖主流程、边界条件与回滚场景",
                owner="TestDesignerAgent",
                outputs=["测试清单", "断言建议", "回归重点"],
            ),
            TaskItem(
                title="上线评审",
                goal="汇总技术风险、监控项和发布检查项",
                owner="ReviewerAgent",
                outputs=["风险列表", "发布检查表"],
            ),
        ]
        return summary, success_metrics, tasks


class CodeLocatorAgent:
    def __init__(self, client: OpenAIResponsesClient | None = None) -> None:
        self.client = client

    def run(self, requirement_text: str, entries: list[RepoEntry]) -> list[FileProfile]:
        ranked = rank_files(requirement_text, entries, limit=5)
        profiles: list[FileProfile] = []
        for entry, score, hits in ranked:
            reason = "文件路径、符号名或源码内容与需求关键词有明显重合"
            profiles.append(
                FileProfile(
                    path=entry.relative_path,
                    language=entry.language,
                    symbols=entry.symbols,
                    keyword_hits=hits,
                    reason=reason,
                    score=score,
                )
            )
        return profiles


class ChangeAdvisorAgent:
    def __init__(self, client: OpenAIResponsesClient | None = None) -> None:
        self.client = client

    def run(
        self,
        requirement_text: str,
        profiles: list[FileProfile],
        entries: list[RepoEntry],
    ) -> list[ChangeRecommendation]:
        entry_map = {entry.relative_path: entry for entry in entries}
        recommendations: list[ChangeRecommendation] = []
        keywords = extract_keywords(requirement_text)

        for profile in profiles:
            entry = entry_map.get(profile.path)
            if not entry:
                continue
            suggested_actions = self._build_actions(profile.path, entry.content, keywords)
            recommendations.append(
                ChangeRecommendation(
                    path=profile.path,
                    summary=f"优先修改 {Path(profile.path).stem} 中与业务状态变更相关的逻辑。",
                    rationale="该文件同时命中需求关键词、核心函数名或服务层职责，最可能承载业务改造入口。",
                    suggested_actions=suggested_actions,
                )
            )
        return recommendations

    def _build_actions(self, relative_path: str, content: str, keywords: list[str]) -> list[str]:
        actions: list[str] = []
        lower_content = content.lower()
        if "cancel" in lower_content or "取消" in "".join(keywords):
            actions.append("补充取消流程的状态机校验，防止重复取消或非法状态跳转。")
        if "refund" in lower_content or "退款" in "".join(keywords):
            actions.append("增加退款幂等控制，并记录退款结果与失败原因。")
        if "inventory" in lower_content or "stock" in lower_content or "库存" in "".join(keywords):
            actions.append("补充库存回补逻辑，并确保支付成功与库存更新之间的顺序一致。")
        if "logger" not in lower_content and "log" not in lower_content:
            actions.append("新增关键日志，记录请求参数、状态变化和异常分支，便于回归与排障。")
        actions.append("为新增分支补充明确的返回值和错误提示，避免上层接口吞掉异常。")
        return actions[:4]


class TestDesignerAgent:
    def __init__(self, client: OpenAIResponsesClient | None = None) -> None:
        self.client = client

    def run(
        self,
        requirement_text: str,
        profiles: list[FileProfile],
    ) -> list[TestCase]:
        keyword_text = " ".join(extract_keywords(requirement_text))
        main_file = profiles[0].path if profiles else "核心服务文件"
        cases = [
            TestCase(
                name="主流程成功用例",
                level="service",
                steps=[
                    f"构造与 {main_file} 相关的正常业务输入",
                    "执行核心服务方法",
                    "检查状态流转、返回值和副作用是否符合预期",
                ],
                expected="主流程执行成功，关键状态、日志和下游动作全部正确。",
            ),
            TestCase(
                name="重复操作幂等用例",
                level="service",
                steps=[
                    "连续两次提交相同请求",
                    "观察第二次请求是否被安全拦截或识别为幂等",
                ],
                expected="不会出现重复扣款、重复退款、重复回补库存等副作用。",
            ),
            TestCase(
                name="异常回滚用例",
                level="integration",
                steps=[
                    "模拟下游依赖失败，如支付或库存服务超时",
                    "执行核心流程并捕获异常",
                ],
                expected="系统能正确回滚或给出可恢复状态，不留下脏数据。",
            ),
        ]
        if "退款" in keyword_text or "refund" in keyword_text:
            cases.append(
                TestCase(
                    name="退款状态校验用例",
                    level="service",
                    steps=[
                        "先创建已支付订单",
                        "触发取消并执行退款逻辑",
                        "验证退款结果与订单状态",
                    ],
                    expected="退款成功后订单进入已取消或已退款状态，且退款记录完整。",
                )
            )
        return cases


class ReviewerAgent:
    def __init__(self, client: OpenAIResponsesClient | None = None) -> None:
        self.client = client

    def run(
        self,
        profiles: list[FileProfile],
        recommendations: list[ChangeRecommendation],
        tests: list[TestCase],
    ) -> list[ReviewNote]:
        notes = [
            ReviewNote(
                title="状态机一致性风险",
                severity="high",
                detail="如果订单、支付、库存分别在不同文件中更新，需要明确失败时的补偿策略，避免状态不一致。",
            ),
            ReviewNote(
                title="幂等与重试风险",
                severity="medium",
                detail="涉及取消、退款、回补库存等动作时，要防止接口重试导致重复副作用。",
            ),
        ]
        if len(profiles) >= 3:
            notes.append(
                ReviewNote(
                    title="跨模块联调风险",
                    severity="medium",
                    detail="本次需求影响多个服务文件，建议在集成环境补充端到端回归。",
                )
            )
        if len(tests) < 3:
            notes.append(
                ReviewNote(
                    title="测试覆盖不足",
                    severity="medium",
                    detail="当前测试计划较少，建议补充边界条件和异常流程。",
                )
            )
        return notes
