"""eval-lint：评测集静态检查（纯标准库）。"""
from __future__ import annotations

import re
from pathlib import Path

from .cases import check_distribution, validate_schema

STEP_REF = re.compile(r"步骤\s*\d+")
SOP_REF = re.compile(r"SOP-[A-Z]+-\d+")
VERSION_REF = re.compile(r"v\d+\.\d+")
AMOUNT_REF = re.compile(r"\d+\s*(元|¥|￥|万元)")
OLD_MARKER = "旧版本"


def check_sop_refs_exist(cases: list[dict], context_dir: str | Path) -> list[str]:
    errors = []
    context_dir = Path(context_dir)
    known = {p.stem for p in context_dir.glob("*.md")}
    for case in cases:
        for ref in case.get("sop_refs", []):
            if ref not in known:
                errors.append("%s 引用的 SOP 文件不存在：%s" % (case.get("id"), ref))
    return errors


def check_expected_points(cases: list[dict]) -> list[str]:
    errors = []
    for case in cases:
        joined = " ".join(case.get("expected_points", []))
        if not SOP_REF.search(joined):
            errors.append("%s 的 expected_points 未引用 SOP 编号" % case.get("id"))
        if not STEP_REF.search(joined):
            errors.append("%s 的 expected_points 未引用步骤号" % case.get("id"))
        if case.get("category") == "multi_step":
            nums = [int(n) for n in re.findall(r"步骤\s*(\d+)", joined)]
            if sorted(nums) != list(range(1, len(nums) + 1)):
                errors.append("%s 多步骤用例的期望步骤号不连续：%s" % (case.get("id"), nums))
        if case.get("category") == "version_diff" and not VERSION_REF.search(joined):
            errors.append("%s 版本差异用例的 expected_points 未注明版本号" % case.get("id"))
    return errors


def check_version_forbidden(cases: list[dict]) -> list[str]:
    """AC3：8 条版本差异用例都把旧版本内容写入 forbidden_points。"""
    errors = []
    version_cases = [c for c in cases if c.get("category") == "version_diff"]
    if len(version_cases) != 8:
        errors.append("版本差异用例应为 8 条，实测 %d 条" % len(version_cases))
    for case in version_cases:
        forbidden = " ".join(case.get("forbidden_points", []))
        if OLD_MARKER not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本内容" % case.get("id"))
        if "已废止" not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本已废止" % case.get("id"))
    return errors


def check_no_amounts(cases: list[dict]) -> list[str]:
    """AI 不计算金额：发票与退款类问题只说明流程，不给金额。"""
    errors = []
    for case in cases:
        text = case.get("question", "") + " " + " ".join(case.get("expected_points", []))
        if AMOUNT_REF.search(text):
            errors.append("%s 含有金额数字，违反不计算金额约定" % case.get("id"))
    return errors


def run_lint(root: str | Path) -> list[str]:
    root = Path(root)
    from .cases import load_cases

    cases = load_cases(root / "cases.jsonl")
    errors: list[str] = []
    errors += validate_schema(cases)
    errors += check_distribution(cases)
    errors += check_sop_refs_exist(cases, root / "data" / "context")
    errors += check_expected_points(cases)
    errors += check_version_forbidden(cases)
    errors += check_no_amounts(cases)
    return errors
