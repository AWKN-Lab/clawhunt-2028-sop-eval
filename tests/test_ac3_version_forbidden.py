"""AC3：8 条版本差异用例都把旧版本内容写入 forbidden_points（脚本检查）。"""
from pathlib import Path

from sop_eval.cases import load_cases
from sop_eval.lint import (
    OLD_SOP_CONTENTS,
    check_version_forbidden,
    new_version_of,
    old_version_of,
    parse_old_sop_contents,
)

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


def test_version_forbidden_check_flags_marker_only_forbidden():
    """M4 反例：只剩“旧版本/已废止”标记、未写入实际旧版内容，必须被拦。

    旧检查只认标记，这种用例会放过去；新检查逐条比对旧版 SOP 文件
    的实际内容，标记齐全但内容为空仍报错。
    """
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_version = old_version_of(old_ref)
    # 标记与旧版本号都在，只缺实际旧版内容：只有内容比对能拦住它。
    victim["forbidden_points"] = ["旧版本 %s 内容，已废止" % old_version]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "只有标记、没有实际旧版内容时检查应报错"
    assert any(victim["id"] in e for e in errors)


def test_version_forbidden_check_flags_wrong_old_version():
    """M4 反例：旧版内容配了新版本号（版本号写错），必须被拦。"""
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    new_ref = next(r for r in victim["sop_refs"] if not r.endswith("-old"))
    old_version = old_version_of(old_ref)
    new_version = new_version_of(new_ref)
    assert old_version and new_version and old_version != new_version
    victim["forbidden_points"] = [
        p.replace(old_version, new_version) for p in victim["forbidden_points"]
    ]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版本号写成新版本号后检查应报错"
    assert any(victim["id"] in e and old_version in e for e in errors)


def test_version_forbidden_check_flags_old_content_under_new_label():
    """M4 反例：旧版内容放进期望要点、贴上新版本标记，必须被拦。"""
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_phrase = OLD_SOP_CONTENTS[old_ref][0]
    victim["expected_points"] = list(victim["expected_points"]) + [
        "%s（按最新版本回答）" % old_phrase
    ]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版内容换新标记放进期望要点后检查应报错"
    assert any(victim["id"] in e and old_phrase in e for e in errors)


def test_old_content_registry_matches_context_files():
    """登记表与旧版 SOP 文件逐条一致：解析三份旧版文件得到的实际
    旧版内容，必须等于 OLD_SOP_CONTENTS 登记表。"""
    parsed = parse_old_sop_contents(ROOT / "data" / "context")
    assert parsed == OLD_SOP_CONTENTS
