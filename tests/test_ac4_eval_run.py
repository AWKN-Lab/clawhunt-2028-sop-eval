"""AC4：用 echo mock 跑通 eval-run 并生成报告。"""
import json
from pathlib import Path

from sop_eval.cases import load_cases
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
