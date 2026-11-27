"""AC2：eval-lint 与 eval-pii-scan 均通过（命令输出）。"""
from pathlib import Path

from sop_eval.cases import check_distribution, load_cases
from sop_eval.lint import check_sop_refs_exist, run_lint
from sop_eval.pii import run_pii_scan, scan_text

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases.jsonl"


def test_eval_lint_passes():
    assert run_lint(ROOT) == []


def test_eval_lint_catches_bad_count():
    cases = load_cases(CASES)[:44]
    assert check_distribution(cases) != []


def test_eval_lint_catches_missing_sop_ref():
    cases = load_cases(CASES)
    cases[0] = dict(cases[0], sop_refs=["SOP-NOT-EXIST-v9.9"])
    assert check_sop_refs_exist(cases, ROOT / "data" / "context") != []


def test_pii_scan_passes():
    assert run_pii_scan(ROOT) == []


def test_pii_scan_catches_phone():
    hits = scan_text("联系方式 13812345678 请回复", "test")
    assert hits, "手机号应被检出"


def test_pii_scan_catches_email():
    hits = scan_text("请发到 someone@example.org", "test")
    assert hits, "邮箱应被检出"
