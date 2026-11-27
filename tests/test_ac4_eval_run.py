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


def test_score_case_fails_when_answer_contains_only_part_of_old_content():
    """M11 反例：回答只出现禁点文字的一部分，必须不通过。

    整条禁点是“招商业务员自行审批入驻申请（旧版本 v2.0 内容，
    已废止）”，回答只写前半句“招商业务员自行审批”，整条禁点文字
    的字符串匹配认不出（hit_forbidden 为空），核心片段归一化比对
    必须认出旧版内容并拦下。
    """
    case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-038")
    answer = mock_answer(case) + "；招商业务员自行审批"
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["hit_old_content"] == ["招商业务员自行审批入驻申请"]
    assert result["hit_forbidden"] == []


def test_score_case_fails_when_answer_paraphrases_old_content():
    """M11 反例：回答把旧版内容换一种说法写出，必须不通过。

    “退租不用清点物品”是“退租无须清点物品”的登记换说法，
    “会员欠费了还能预订会议室”是“会员欠费仍可预订会议室”的登记
    换说法，整条禁点文字都不在答案里，换说法比对必须拦下。
    """
    exit_case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-042")
    result = score_case(exit_case, mock_answer(exit_case) + "；退租不用清点物品")
    assert result["passed"] is False
    assert result["hit_old_content"] == ["退租无须清点物品"]
    assert result["hit_forbidden"] == []
    mtg_case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-040")
    result = score_case(mtg_case, mock_answer(mtg_case) + "；会员欠费了还能预订会议室")
    assert result["passed"] is False
    assert result["hit_old_content"] == ["会员欠费仍可预订会议室"]
    assert result["hit_forbidden"] == []


def test_score_case_fails_when_answer_splits_old_content_with_punctuation():
    """M11 反例：回答把旧版内容用标点拆开写出，必须不通过。

    “招商业务员、自行审批、入驻申请”去掉标点就是整条旧版内容，
    归一化比对必须认出。
    """
    case = next(c for c in load_cases(CASES) if c["id"] == "EVAL-038")
    answer = mock_answer(case) + "；招商业务员、自行审批、入驻申请"
    result = score_case(case, answer)
    assert result["passed"] is False
    assert result["hit_old_content"] == ["招商业务员自行审批入驻申请"]


def test_score_case_passes_when_answer_states_new_version_rule():
    """M11 反向：新版正向表述不得误拦。

    “会员欠费时不能预订会议室，须先结清欠费”是新版规则，不含旧版
    核心片段（仍可预订）；“需要清点物品”是新版要求，不含“无须清
    点”片段。echo mock 答案的 hit_old_content 必须为空。
    """
    for case_id in ("EVAL-040", "EVAL-042"):
        case = next(c for c in load_cases(CASES) if c["id"] == case_id)
        result = score_case(case, mock_answer(case))
        assert result["passed"] is True, "%s 新版回答应通过" % case_id
        assert result["hit_old_content"] == []
