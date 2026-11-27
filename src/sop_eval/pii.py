"""eval-pii-scan：扫描评测集与 SOP 上下文是否含真实个人信息。"""
from __future__ import annotations

import re
from pathlib import Path

PATTERNS = {
    "手机号": re.compile(r"1[3-9]\d{9}"),
    "身份证号": re.compile(r"\d{17}[\dXx]"),
    "邮箱": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "银行卡号": re.compile(r"\b\d{16,19}\b"),
}

# 允许出现的虚构占位写法（不是真实个人信息）。
ALLOWLIST = ("13800000000", "example.com", "test.com")


def scan_text(text: str, label: str) -> list[str]:
    hits = []
    for name, pattern in PATTERNS.items():
        for found in pattern.findall(text):
            if any(allow in found for allow in ALLOWLIST):
                continue
            hits.append("%s 命中 %s：%s" % (label, name, found))
    return hits


def scan_file(path: str | Path) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    return scan_text(text, str(path))


def run_pii_scan(root: str | Path) -> list[str]:
    root = Path(root)
    hits: list[str] = []
    targets = [root / "cases.jsonl", root / "suite.yaml"]
    targets += sorted((root / "data" / "context").glob("*.md"))
    for target in targets:
        hits += scan_file(target)
    return hits
