"""通用检查：结构、金额禁令、SOP 引用、上下文完整性。"""
import re
from pathlib import Path

from sop_eval.cases import load_cases, validate_schema
from sop_eval.lint import check_expected_points, check_no_amounts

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
