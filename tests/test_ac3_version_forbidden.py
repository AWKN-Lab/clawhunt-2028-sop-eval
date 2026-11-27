"""AC3：8 条版本差异用例都把旧版本内容写入 forbidden_points（脚本检查）。"""
from pathlib import Path

from sop_eval.cases import load_cases
from sop_eval.lint import (
    OLD_SOP_CONTENTS,
    check_version_forbidden,
    find_bound_old_content,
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


def test_version_forbidden_check_flags_split_content_and_version():
    """M11 反例：旧版内容与旧版本号分在两条禁点，必须被拦。

    旧检查把全部禁点拼成一个字符串查，内容在一条、版本号在另一条
    也能通过；新检查逐条禁点单查绑定，只有同一条禁点同时含整条
    旧版内容与旧版本号才算绑定。本用例的唯一错误来源就是绑定检查：
    第 1 条只有内容无版本号，第 2 条只有版本号无“旧版本”标记，错配
    检查与标记检查都拦不住它。
    """
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_version = old_version_of(old_ref)
    old_phrase = OLD_SOP_CONTENTS[old_ref][0]
    victim["forbidden_points"] = [
        "%s（旧版本内容，已废止）" % old_phrase,
        "版本号 %s" % old_version,
    ]
    assert find_bound_old_content(victim["forbidden_points"], old_version, [old_phrase]) == []
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版内容与旧版本号分在两条禁点时检查应报错"
    assert any(victim["id"] in e and "同一条禁点" in e for e in errors)


def test_version_forbidden_check_flags_content_right_version_wrong():
    """M11 反例：内容对、版本号错，必须被拦。

    原禁点保持绑定通过，另加一条禁点：整条旧版内容写对，版本号却
    写成新版本号。绑定检查放过它（原禁点已绑定），错配检查逐条禁点
    单查，必须拦下这条。
    """
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    new_ref = next(r for r in victim["sop_refs"] if not r.endswith("-old"))
    old_version = old_version_of(old_ref)
    new_version = new_version_of(new_ref)
    old_phrase = OLD_SOP_CONTENTS[old_ref][0]
    assert old_version and new_version and old_version != new_version
    victim["forbidden_points"] = list(victim["forbidden_points"]) + [
        "%s（旧版本 %s 内容，已废止）" % (old_phrase, new_version)
    ]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版内容对、版本号写成新版本号时检查应报错"
    assert any(victim["id"] in e and "版本号错" in e and old_version in e for e in errors)


def test_version_forbidden_check_flags_version_right_content_wrong():
    """M11 反例：版本号对、内容错，必须被拦。

    原禁点保持绑定通过，另加一条禁点：旧版本号与“旧版本”标记都对，
    内容却是新版表述（站点负责人审批），不是该旧版文件的实际旧版
    内容。绑定检查放过它（原禁点已绑定），错配检查逐条禁点单查，
    必须拦下这条。
    """
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_version = old_version_of(old_ref)
    victim["forbidden_points"] = list(victim["forbidden_points"]) + [
        "站点负责人审批（旧版本 %s 内容，已废止）" % old_version
    ]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版本号对、内容不是旧版实际内容时检查应报错"
    assert any(victim["id"] in e and "内容错" in e and old_version in e for e in errors)


def test_version_forbidden_check_passes_when_bound_point_is_punctuated():
    """M11：同一条禁点里旧版内容被标点拆开、版本号齐全，归一化后
    仍算绑定通过——绑定比对去掉标点与空格，不只做字面匹配。"""
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_version = old_version_of(old_ref)
    old_phrase = OLD_SOP_CONTENTS[old_ref][0]
    punctuated = "、".join(old_phrase)
    victim["forbidden_points"] = [
        "%s（旧版本 %s 内容，已废止）" % (punctuated, old_version)
    ]
    assert find_bound_old_content(victim["forbidden_points"], old_version, [old_phrase])
    assert check_version_forbidden(tampered, ROOT / "data" / "context") == []


def test_version_forbidden_check_flags_paraphrased_old_content_in_expected():
    """M11 反例：旧版内容换说法放进期望要点，必须被拦。

    “业务员自己审批入驻申请”是旧版内容“招商业务员自行审批入驻
    申请”的登记换说法，整条短语字面不在期望要点里，归一化换说法
    比对必须认出并拦下。
    """
    cases = load_cases(CASES)
    tampered = [dict(c) for c in cases]
    victim = next(c for c in tampered if c["category"] == "version_diff")
    old_ref = next(r for r in victim["sop_refs"] if r.endswith("-old"))
    old_phrase = OLD_SOP_CONTENTS[old_ref][0]
    victim["expected_points"] = list(victim["expected_points"]) + [
        "业务员自己审批入驻申请（按最新版本回答）"
    ]
    errors = check_version_forbidden(tampered, ROOT / "data" / "context")
    assert errors, "旧版内容换说法放进期望要点后检查应报错"
    assert any(victim["id"] in e and old_phrase in e for e in errors)
