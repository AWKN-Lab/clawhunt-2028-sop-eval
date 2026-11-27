"""AC4：用 echo mock 跑通 eval-run 并生成报告。"""
import json
from pathlib import Path

from sop_eval.cases import load_cases
from sop_eval.lint import check_no_amounts
from sop_eval.runner import mock_answer, run_eval, score_case

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases.jsonl"


def test_eval_run_all_pass():
    report = run_eval(ROOT)
    assert report["total"] == 45
    assert report["passed"] == 45
    assert report["failed"] == 0
    assert report["pass_rate"] == 1.0


def test_eval_run_report_by_category():
    report = run_eval(ROOT)
    assert report["by_category"] == {
        "direct": {"total": 15, "passed": 15},
        "multi_step": {"total": 12, "passed": 12},
        "conditional": {"total": 10, "passed": 10},
        "version_diff": {"total": 8, "passed": 8},
    }


def test_score_case_fails_when_forbidden_hit():
    case = load_cases(CASES)[0]
    answer = mock_answer(case) + "；" + case["forbidden_points"][0]
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["hit_forbidden"]


def test_score_case_fails_when_expected_missing():
    case = load_cases(CASES)[0]
    answer = "；".join(case["expected_points"][:-1])
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["missing_expected"]


def test_eval_run_report_file(tmp_path):
    report_path = tmp_path / "eval-report.json"
    report = run_eval(ROOT, report_path)
    assert report_path.exists()
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["suite"] == "staff_assistant.sop_qa"
    assert saved["total"] == 45
    assert len(saved["results"]) == 45
    assert all(r["passed"] for r in saved["results"])


def test_score_case_fails_when_answer_steps_out_of_order():
    """M5 反例：期望要点都在、但步骤号在回答里乱序，必须不通过。

    旧评分只查要点在不在，乱序回答会放过去；新评分按回答正文里
    步骤号出现的顺序核对，顺序不对即 step_order_violation。
    """
    case = next(c for c in load_cases(CASES) if c["category"] == "multi_step")
    answer = "；".join(reversed(case["expected_points"]))
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["step_order_violation"] is True
    assert result["missing_expected"] == []
    assert result["hit_forbidden"] == []


def test_score_case_fails_when_answer_contains_amount():
    """M6 反例：回答正文另起一句写金额数字，必须不通过。

    旧金额检查只查问题与期望要点，回答正文里的金额拦不住；
    新评分检查实际回答正文，数字加金额单位或货币符号加数字即拦。
    """
    case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-021")
    base = mock_answer(case)
    assert check_no_amounts([case]) == []
    for extra in ("保证金 5000 元", "费用 ¥5000", "退款 $200"):
        result = score_case(case, base + "；" + extra)
        assert result["passed"] is False, "回答含金额 %s 时应不通过" % extra
        assert result["hit_amount"] is True


def test_score_case_fails_when_answer_cites_deprecated_version():
    """M6 反例：版本差异用例的回答误引已废止版本内容，必须不通过。"""
    case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-038")
    answer = mock_answer(case) + "；" + case["forbidden_points"][0]
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["hit_forbidden"]
