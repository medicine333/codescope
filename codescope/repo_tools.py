from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


EXCLUDED_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "artifacts",
}

TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".java",
    ".go",
    ".rb",
    ".php",
    ".cs",
    ".json",
    ".md",
    ".yaml",
    ".yml",
}


@dataclass
class RepoEntry:
    relative_path: str
    absolute_path: Path
    language: str
    content: str
    symbols: list[str]


def detect_language(path: Path) -> str:
    mapping = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".java": "java",
        ".go": "go",
        ".rb": "ruby",
        ".php": "php",
        ".cs": "csharp",
        ".json": "json",
        ".md": "markdown",
        ".yaml": "yaml",
        ".yml": "yaml",
    }
    return mapping.get(path.suffix.lower(), "text")


def extract_keywords(text: str) -> list[str]:
    unique: list[str] = []
    seen: set[str] = set()
    domain_map = {
        "订单": ["订单", "order"],
        "支付": ["支付", "payment", "paid"],
        "退款": ["退款", "refund"],
        "库存": ["库存", "inventory", "stock"],
        "取消": ["取消", "cancel"],
        "幂等": ["幂等", "idempot"],
        "日志": ["日志", "log", "logger"],
        "测试": ["测试", "test"],
    }
    lowered = text.lower()
    for label, aliases in domain_map.items():
        if any(alias in lowered for alias in aliases):
            unique.append(label)
            seen.add(label)

    tokens = re.findall(r"[A-Za-z_]{2,}|[\u4e00-\u9fff]{2,}", lowered)
    stop_words = {
        "需求",
        "需要",
        "以及",
        "可以",
        "支持",
        "进行",
        "功能",
        "一个",
        "如果",
        "用户",
        "系统",
        "当前",
        "完成",
        "相关",
        "and",
        "the",
        "for",
        "with",
        "that",
        "this",
        "from",
    }
    for token in tokens:
        if re.fullmatch(r"[\u4e00-\u9fff]+", token) and len(token) > 8:
            continue
        if token in stop_words or len(token) < 2:
            continue
        if token not in seen:
            unique.append(token)
            seen.add(token)
    return unique


def extract_symbols(content: str) -> list[str]:
    patterns = [
        r"def\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"class\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"function\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"const\s+([A-Za-z_][A-Za-z0-9_]*)\s*=",
    ]
    symbols: list[str] = []
    seen: set[str] = set()
    for pattern in patterns:
        for match in re.findall(pattern, content):
            if match not in seen:
                seen.add(match)
                symbols.append(match)
    return symbols[:12]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def scan_repository(repo_path: Path) -> list[RepoEntry]:
    entries: list[RepoEntry] = []
    for path in repo_path.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        content = read_text(path)
        entries.append(
            RepoEntry(
                relative_path=path.relative_to(repo_path).as_posix(),
                absolute_path=path,
                language=detect_language(path),
                content=content,
                symbols=extract_symbols(content),
            )
        )
    return entries


def summarize_repository(entries: list[RepoEntry]) -> str:
    if not entries:
        return "仓库中没有可分析的源码文件。"
    languages: dict[str, int] = {}
    for entry in entries:
        languages[entry.language] = languages.get(entry.language, 0) + 1
    language_summary = ", ".join(
        f"{language}:{count}" for language, count in sorted(languages.items())
    )
    notable = ", ".join(entry.relative_path for entry in entries[:6])
    return f"文件数 {len(entries)}，语言分布 {language_summary}。样例文件：{notable}"


def rank_files(requirement_text: str, entries: list[RepoEntry], limit: int = 5) -> list[tuple[RepoEntry, int, list[str]]]:
    keywords = extract_keywords(requirement_text)
    ranked: list[tuple[RepoEntry, int, list[str]]] = []
    for entry in entries:
        haystack = f"{entry.relative_path.lower()} {' '.join(entry.symbols).lower()} {entry.content.lower()[:4000]}"
        hits = [keyword for keyword in keywords if keyword in haystack]
        score = len(hits) * 3
        if any(keyword in entry.relative_path.lower() for keyword in keywords):
            score += 2
        if entry.relative_path.endswith(("service.py", "controller.py", "api.py")):
            score += 1
        if score:
            ranked.append((entry, score, hits[:8]))
    ranked.sort(key=lambda item: item[1], reverse=True)
    return ranked[:limit]
