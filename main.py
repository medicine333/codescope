from __future__ import annotations

import argparse
from pathlib import Path

from codescope.workflow import DevAutomationWorkflow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CodeScope：代码变更影响分析与测试规划工具"
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("sample_repo"),
        help="待分析代码仓库路径，默认 sample_repo",
    )
    parser.add_argument(
        "--requirement",
        type=Path,
        default=Path("sample_requirement.md"),
        help="需求文档路径，默认 sample_requirement.md",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts"),
        help="输出目录，默认 artifacts",
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "rule", "openai"],
        default="auto",
        help="运行模式：auto 会自动判断是否使用 OpenAI",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    workflow = DevAutomationWorkflow(mode=args.mode)
    result = workflow.run(
        repo_path=args.repo.resolve(),
        requirement_path=args.requirement.resolve(),
        output_dir=args.output_dir.resolve(),
    )

    print(f"[mode] {result.mode}")
    print(f"[report] {result.markdown_report_path}")
    print(f"[json] {result.json_report_path}")
    print("")
    print(result.console_summary())


if __name__ == "__main__":
    main()
