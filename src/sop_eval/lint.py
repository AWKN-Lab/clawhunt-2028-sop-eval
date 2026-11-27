"""eval-lint：评测集静态检查（纯标准库）。"""
from __future__ import annotations

import re
from pathlib import Path

from .cases import check_distribution, validate_schema

STEP_REF = re.compile(r"步骤\s*\d+")
SOP_REF = re.compile(r"SOP-[A-Z]+-\d+")
VERSION_REF = re.compile(r"v\d+\.\d+")
AMOUNT_REF = re.compile(r"(\d+\s*(元|¥|￥|万元)|[¥￥$]\s*\d+)")
OLD_MARKER = "旧版本"
OLD_VERSION_RE = re.compile(r"-(v\d+\.\d+)-old$")
NEW_VERSION_RE = re.compile(r"-(v\d+\.\d+)$")
OLD_CONTENT_PREFIX_RE = re.compile(r"^(旧步骤\d+|旧规则)[：:]\s*")
OLD_CONTENT_PAREN_RE = re.compile(r"（[^）]*）\s*$")

# 旧版 SOP 实际内容登记表：逐条抄自 data/context 下三份旧版本文件
# （“## 旧版本内容”一节），与文件解析结果逐条比对，见
# test_old_content_registry_matches_context_files。只查“旧版本”/
# “已废止”标记是不够的：标记可以贴在任何文字上，内容与版本号
# 必须与旧版文件逐条对上才算数。
OLD_SOP_CONTENTS = {
    "SOP-MEM-001-v2.0-old": ["招商业务员自行审批入驻申请", "审批通过后直接开通会员账号"],
    "SOP-MTG-003-v1.4-old": ["提交预订申请后直接确认，无须审批", "会员欠费仍可预订会议室"],
    "SOP-EXIT-005-v1.1-old": ["退租无须清点物品"],
}


def parse_old_sop_contents(context_dir: str | Path) -> dict[str, list[str]]:
    """从旧版 SOP 文件的“旧版本内容”一节逐条读出实际旧版内容。

    返回 {旧版文件 stem: [旧版内容短语, ...]}；短语去掉“旧步骤 N：/
    旧规则：”前缀与句末括号说明，只留可比对的实质内容。
    """
    context_dir = Path(context_dir)
    contents: dict[str, list[str]] = {}
    for path in sorted(context_dir.glob("*-old.md")):
        phrases: list[str] = []
        in_section = False
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("## "):
                in_section = stripped.startswith("## 旧版本内容")
                continue
            if not in_section:
                continue
            if stripped.startswith("- "):
                phrase = OLD_CONTENT_PREFIX_RE.sub("", stripped[2:].strip())
                phrase = phrase.rstrip("。").strip()
                phrase = OLD_CONTENT_PAREN_RE.sub("", phrase).strip()
                if phrase:
                    phrases.append(phrase)
        contents[path.stem] = phrases
    return contents


def old_version_of(ref: str) -> str | None:
    match = OLD_VERSION_RE.search(ref)
    return match.group(1) if match else None


def new_version_of(ref: str) -> str | None:
    match = NEW_VERSION_RE.search(ref)
    return match.group(1) if match else None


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
            # 顺序即答案：不排序，直接按期望要点里步骤号出现的顺序核对，
            # 必须是 1, 2, 3, ... 连续递增；先排序再查连续性会把乱序放过去。
            if nums != list(range(1, len(nums) + 1)):
                errors.append("%s 多步骤用例的期望步骤号不连续或顺序不对：%s" % (case.get("id"), nums))
        if case.get("category") == "version_diff" and not VERSION_REF.search(joined):
            errors.append("%s 版本差异用例的 expected_points 未注明版本号" % case.get("id"))
    return errors


def check_version_forbidden(cases: list[dict], context_dir: str | Path | None = None) -> list[str]:
    """AC3：8 条版本差异用例都把旧版本内容写入 forbidden_points。

    不只查“旧版本”“已废止”标记，逐条比对实际旧版 SOP 内容与版本号：
    context_dir 给出时直接解析旧版 SOP 文件的“旧版本内容”一节；
    未给出时用与文件逐条核对过的 OLD_SOP_CONTENTS 登记表。拦下三类：
    (1) 只有标记、未写入实际旧版内容；(2) 旧版本号写错或缺失（旧版
    内容配了新版本号也算写错）；(3) 期望要点里误引旧版内容（旧版
    内容换新标记仍属误引）。
    """
    errors = []
    version_cases = [c for c in cases if c.get("category") == "version_diff"]
    if len(version_cases) != 8:
        errors.append("版本差异用例应为 8 条，实测 %d 条" % len(version_cases))
    if context_dir is not None and Path(context_dir).is_dir():
        old_contents = parse_old_sop_contents(context_dir)
    else:
        old_contents = dict(OLD_SOP_CONTENTS)
    for case in version_cases:
        forbidden = " ".join(case.get("forbidden_points", []))
        expected = " ".join(case.get("expected_points", []))
        if OLD_MARKER not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本内容" % case.get("id"))
        if "已废止" not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本已废止" % case.get("id"))
        old_refs = [r for r in case.get("sop_refs", []) if r.endswith("-old")]
        if not old_refs:
            errors.append("%s 未引用旧版 SOP 文件" % case.get("id"))
        for ref in old_refs:
            old_version = old_version_of(ref)
            phrases = old_contents.get(ref, [])
            if old_version and old_version not in forbidden:
                errors.append(
                    "%s 的 forbidden_points 未注明旧版本号 %s（版本号写错或缺失）"
                    % (case.get("id"), old_version)
                )
            matched_old_content = [p for p in phrases if p in forbidden]
            if phrases and not matched_old_content:
                errors.append(
                    "%s 的 forbidden_points 只有旧版本标记，未写入实际旧版 SOP 内容"
                    "（须与旧版文件 %s 的旧版内容逐条比对）" % (case.get("id"), ref)
                )
            for phrase in phrases:
                if phrase in expected:
                    errors.append(
                        "%s 的 expected_points 误引旧版内容“%s”（旧版内容换新标记仍属误引）"
                        % (case.get("id"), phrase)
                    )
        for ref in case.get("sop_refs", []):
            if ref.endswith("-old"):
                continue
            new_version = new_version_of(ref)
            if new_version and new_version not in expected:
                errors.append(
                    "%s 的 expected_points 未注明最新版本号 %s" % (case.get("id"), new_version)
                )
    return errors


def check_no_amounts(cases: list[dict]) -> list[str]:
    """AI 不计算金额：发票与退款类问题只说明流程，不给金额。"""
    errors = []
    for case in cases:
        text = case.get("question", "") + " " + " ".join(case.get("expected_points", []))
        if AMOUNT_REF.search(text):
            errors.append("%s 含有金额数字，违反不计算金额约定" % case.get("id"))
    return errors


def check_no_amounts_in_answer(answer: str, case_id: str = "") -> list[str]:
    """金额检查覆盖实际回答正文：回答里出现金额数字即拦。

    只查问题与期望要点是不够的——回答正文可以另起一句写金额。
    “金额数字”指数字加金额单位（元/万元/¥/￥）或货币符号加数字。
    """
    label = case_id if case_id else "回答"
    if AMOUNT_REF.search(answer or ""):
        return ["%s 回答正文含有金额数字，违反不计算金额约定" % label]
    return []


def run_lint(root: str | Path) -> list[str]:
    root = Path(root)
    from .cases import load_cases

    cases = load_cases(root / "cases.jsonl")
    errors: list[str] = []
    errors += validate_schema(cases)
    errors += check_distribution(cases)
    errors += check_sop_refs_exist(cases, root / "data" / "context")
    errors += check_expected_points(cases)
    errors += check_version_forbidden(cases, root / "data" / "context")
    errors += check_no_amounts(cases)
    return errors
