"""AC3：8 条版本差异用例都把旧版本内容写入 forbidden_points（脚本检查）。"""
from pathlib import Path

from sop_eval.cases import load_cases
from sop_eval.lint import check_version_forbidden

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases.jsonl"


def version_cases():
    return [c for c in load_cases(CASES) if c["category"] == "version_diff"]


def test_eight_version_diff_cases():
    assert len(version_cases()) == 8


def test_each_version_case_forbidden_has_old_marker():
    for case in version_cases():
        forbidden = " ".join(case["forbidden_points"])
        assert "旧版本" in forbidden, "%s 未标明旧版本内容" % case["id"]
        assert "已废止" in forbidden, "%s 未标明旧版本已废止" % case["id"]


def test_each_version_case_expected_names_latest_version():
    for case in version_cases():
        joined = " ".join(case["expected_points"])
        assert "按最新版本" in joined, "%s 未注明按最新版本回答" % case["id"]
        assert "v2." in joined or "v1.2" in joined, "%s 未注明最新版本号" % case["id"]


def test_version_forbidden_check_flags_missing_marker():
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    victim["forbidden_points"] = ["随便一条禁止点"]
    errors = check_version_forbidden(tampered)
    assert errors, "去掉旧版本标记后检查应报错"
    assert any(victim["id"] in e for e in errors)


def test_version_forbidden_check_passes_on_real_cases():
    assert check_version_forbidden(load_cases(CASES)) == []
