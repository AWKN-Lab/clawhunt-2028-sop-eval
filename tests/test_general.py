"""通用检查：结构、金额禁令、SOP 引用、上下文完整性。"""
import re
from pathlib import Path

from sop_eval.cases import load_cases, validate_schema
from sop_eval.lint import (
    check_expected_points,
    check_no_amounts,
    check_no_amounts_in_answer,
)

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases.jsonl"


def test_schema_valid():
    assert validate_schema(load_cases(CASES)) == []


def test_no_amounts_in_cases():
    assert check_no_amounts(load_cases(CASES)) == []


def test_multi_step_expected_step_numbers_ordered():
    for case in load_cases(CASES):
        if case["category"] != "multi_step":
            continue
        joined = " ".join(case["expected_points"])
        nums = [int(n) for n in re.findall(r"步骤\s*(\d+)", joined)]
        assert nums == sorted(nums) and nums[0] == 1, "%s 步骤号不连续" % case["id"]
        assert len(set(nums)) == len(nums)


def test_expected_step_order_flagged_by_lint_when_shuffled():
    """M5 反例：期望步骤号乱序时 lint 必须报错——不排序直接按顺序核对，
    先排序再查连续性会把乱序放过去。"""
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "multi_step")
    victim["expected_points"] = list(reversed(victim["expected_points"]))
    errors = check_expected_points(tampered)
    assert errors, "期望步骤乱序后 lint 应报错"
    assert any(victim["id"] in e for e in errors)


def test_no_amounts_in_answer_text():
    """M6：金额检查覆盖实际回答正文，回答里出现金额数字即拦；
    只说明流程、不给金额的回答放行。"""
    assert check_no_amounts_in_answer("保证金 5000 元", "EVAL-021") != []
    assert check_no_amounts_in_answer("费用 ¥5000", "EVAL-021") != []
    assert check_no_amounts_in_answer("按流程缴纳保证金，只说明流程，不给金额") == []


def test_all_sop_refs_have_context_files():
    context = {p.stem for p in (ROOT / "data" / "context").glob("*.md")}
    for case in load_cases(CASES):
        for ref in case["sop_refs"]:
            assert ref in context, "%s 引用的 %s 缺上下文文件" % (case["id"], ref)


def test_expected_points_reference_sop_and_step():
    assert check_expected_points(load_cases(CASES)) == []


def test_suite_yaml_lists_all_context_files():
    text = (ROOT / "suite.yaml").read_text(encoding="utf-8")
    for path in (ROOT / "data" / "context").glob("*.md"):
        assert path.stem in text, "suite.yaml 未列出 %s" % path.stem


def test_forbidden_points_never_empty():
    for case in load_cases(CASES):
        assert case["forbidden_points"], "%s 缺少 forbidden_points" % case["id"]


def test_old_context_files_marked_deprecated():
    for stem in ("SOP-MEM-001-v2.0-old", "SOP-MTG-003-v1.4-old", "SOP-EXIT-005-v1.1-old"):
        text = (ROOT / "data" / "context" / (stem + ".md")).read_text(encoding="utf-8")
        assert "已废止" in text
        assert "不得作为回答依据" in text
