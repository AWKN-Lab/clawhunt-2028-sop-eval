"""eval-run：用 echo mock 跑通评测并生成报告（纯标准库）。

echo mock 的含义：被测助手以回显方式输出 expected_points 拼成的答案，
即模拟一次“按期望要点回答”的调用；评分只做两件事——期望要点是否
都在答案里、forbidden_points 是否都不在答案里。真实被测工具接入时
把 mock_answer 换成真实调用即可，评分函数不变。
"""
from __future__ import annotations

import json
from pathlib import Path

from .cases import load_cases


def mock_answer(case: dict) -> str:
    return "；".join(case.get("expected_points", []))


def score_case(case: dict, answer: str) -> dict:
    missing = [p for p in case.get("expected_points", []) if p not in answer]
    hit_forbidden = [p for p in case.get("forbidden_points", []) if p in answer]
    passed = not missing and not hit_forbidden
    return {
        "id": case.get("id"),
        "category": case.get("category"),
        "passed": passed,
        "missing_expected": missing,
        "hit_forbidden": hit_forbidden,
    }


def run_eval(root: str | Path, report_path: str | Path | None = None) -> dict:
    root = Path(root)
    cases = load_cases(root / "cases.jsonl")
    results = [score_case(case, mock_answer(case)) for case in cases]
    passed = sum(1 for r in results if r["passed"])
    by_category: dict[str, dict[str, int]] = {}
    for result in results:
        bucket = by_category.setdefault(result["category"], {"total": 0, "passed": 0})
        bucket["total"] += 1
        bucket["passed"] += 1 if result["passed"] else 0
    report = {
        "suite": "staff_assistant.sop_qa",
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": passed / len(results) if results else 0,
        "by_category": by_category,
        "results": results,
    }
    if report_path is not None:
        report_path = Path(report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
