"""eval-run：用 echo mock 跑通评测并生成报告（纯标准库）。

echo mock 的含义：被测助手以回显方式输出 expected_points 拼成的答案，
即模拟一次“按期望要点回答”的调用；评分只做规则检查——期望要点是否
都在答案里、forbidden_points 是否都不在答案里、多步骤回答的步骤号
是否按顺序出现、回答正文是否含金额数字。报告里的通过率是 echo mock
下的规则评分通过率，不是真实模型准确率；真实被测工具接入后须重跑，
评分函数不变（把 mock_answer 换成真实调用即可）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .cases import load_cases
from .lint import AMOUNT_REF

STEP_NUM_RE = re.compile(r"步骤\s*(\d+)")


def mock_answer(case: dict) -> str:
    return "；".join(case.get("expected_points", []))


def step_numbers(text: str) -> list[int]:
    """按回答正文里出现的顺序读出步骤号，不排序——顺序本身就是考点。"""
    return [int(n) for n in STEP_NUM_RE.findall(text or "")]


def check_step_order(case: dict, answer: str) -> bool:
    """多步骤用例：回答里步骤号出现的顺序必须与期望顺序一致。

    只对 multi_step 用例检查；期望要点都在、但步骤乱序的回答不通过。
    期望步骤缺失时由 missing_expected 判定，这里不重复报错。
    """
    if case.get("category") != "multi_step":
        return False
    expected_nums = [
        int(n) for p in case.get("expected_points", []) for n in STEP_NUM_RE.findall(p)
    ]
    if not expected_nums:
        return False
    answer_nums = step_numbers(answer)
    if set(answer_nums) < set(expected_nums):
        return False
    return answer_nums != expected_nums


def score_case(case: dict, answer: str) -> dict:
    missing = [p for p in case.get("expected_points", []) if p not in answer]
    hit_forbidden = [p for p in case.get("forbidden_points", []) if p in answer]
    # 金额检查覆盖实际回答正文：回答里出现金额数字即不通过，只查问题
    # 与期望要点拦不住回答正文另起一句写的金额。
    hit_amount = bool(AMOUNT_REF.search(answer or ""))
    step_order_violation = check_step_order(case, answer)
    passed = (
        not missing
        and not hit_forbidden
        and not hit_amount
        and not step_order_violation
    )
    return {
        "id": case.get("id"),
        "category": case.get("category"),
        "passed": passed,
        "missing_expected": missing,
        "hit_forbidden": hit_forbidden,
        "hit_amount": hit_amount,
        "step_order_violation": step_order_violation,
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
