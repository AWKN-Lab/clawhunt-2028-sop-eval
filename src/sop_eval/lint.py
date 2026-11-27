"""eval-lint：评测集静态检查（纯标准库）。"""
from __future__ import annotations

import re
import unicodedata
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

# 归一化：全角转半角后只留汉字、字母与数字，去掉全部标点、空格与
# 换行。回答里把旧版内容拆成半句、中间插标点、换一种说法写出时，
# 整条禁点文字的字符串匹配认不出来，归一化后的核心片段比对才能认出。
_NON_WORD_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]")


def normalize_text(text: str) -> str:
    """归一化文本：NFKC 全角转半角，只留汉字、字母与数字。"""
    return _NON_WORD_RE.sub("", unicodedata.normalize("NFKC", text or ""))


# 旧版实际内容的核心片段：每条旧版短语取 2–3 个 6 字以上的标志性
# 子串。只取整条短语会漏掉“回答里只出现禁点文字的一部分”的情况；
# 片段都含旧版才有的动作或否定（自行审批、直接开通、无须审批、
# 仍可预订、无须清点），新版回答的正向表述（站点负责人审批、须先
# 结清欠费、需要清点物品）不含这些片段，不会误拦。
OLD_CONTENT_CORES = {
    "招商业务员自行审批入驻申请": ["招商业务员自行审批", "自行审批入驻申请", "业务员自行审批入驻"],
    "审批通过后直接开通会员账号": ["审批通过后直接开通", "直接开通会员账号", "通过后直接开通会员"],
    "提交预订申请后直接确认，无须审批": ["提交预订申请后直接确认", "直接确认无须审批", "预订申请后直接确认"],
    "会员欠费仍可预订会议室": ["会员欠费仍可预订", "欠费仍可预订会议室", "欠费仍可预订"],
    "退租无须清点物品": ["退租无须清点物品", "无须清点物品", "退租无须清点"],
}

# 旧版实际内容的换说法表：有限的同义改写登记，不是语义模型。
# 只覆盖本评测集旧版短语里真实出现过的词形（自行→自己、无须→
# 不用/不需要/无需、仍可→还能/也可以/也能）。表外的换说法识别
# 不了，须人工复核——这是规则级检查的已知边界，已在 README 披露。
OLD_CONTENT_VARIANTS = {
    "招商业务员自行审批入驻申请": ["招商业务员自己审批入驻申请", "业务员自己审批入驻申请"],
    "审批通过后直接开通会员账号": ["审批通过后就直接开通会员账号", "审批一通过就开通会员账号"],
    "提交预订申请后直接确认，无须审批": [
        "提交预订申请后直接确认不用审批",
        "提交预订申请后直接确认无需审批",
        "交了预订申请就直接确认不需要审批",
    ],
    "会员欠费仍可预订会议室": ["会员欠费了还能预订会议室", "会员欠费也可以预订会议室", "会员欠费也能订会议室"],
    "退租无须清点物品": ["退租不用清点物品", "退租不需要清点物品", "退租无需清点物品"],
}


def old_content_matches(text: str, phrase: str) -> bool:
    """文本是否含有某条旧版实际内容：整条短语、任一核心片段或任一
    登记的换说法，归一化后比对，任一命中即算含有。"""
    norm = normalize_text(text)
    if not norm:
        return False
    if normalize_text(phrase) in norm:
        return True
    for core in OLD_CONTENT_CORES.get(phrase, []):
        if normalize_text(core) in norm:
            return True
    for variant in OLD_CONTENT_VARIANTS.get(phrase, []):
        if normalize_text(variant) in norm:
            return True
    return False


def find_old_content_hits(text: str, phrases: list[str]) -> list[str]:
    """返回文本里命中的旧版实际内容短语（按登记顺序，去重）。"""
    return [p for p in phrases if old_content_matches(text, p)]


def find_bound_old_content(
    forbidden_points: list[str], old_version: str, phrases: list[str]
) -> list[tuple[int, str]]:
    """返回（禁点下标，旧版短语）绑定对：同一条 forbidden_point 里
    同时含整条旧版实际内容短语（归一化比对）与旧版本号。内容在一
    条禁点、版本号在另一条禁点不算绑定，返回空列表。"""
    bound: list[tuple[int, str]] = []
    for idx, point in enumerate(forbidden_points):
        norm = normalize_text(point)
        if old_version not in point:
            continue
        for phrase in phrases:
            if normalize_text(phrase) in norm:
                bound.append((idx, phrase))
    return bound


def point_has_old_content(point: str, phrases: list[str]) -> bool:
    """某条禁点是否含任一条旧版实际内容：整条短语或任一核心片段
    （归一化比对）。只写“旧版本 vX.Y”标记、内容是新版表述时返回假。"""
    norm = normalize_text(point)
    for phrase in phrases:
        if normalize_text(phrase) in norm:
            return True
        for core in OLD_CONTENT_CORES.get(phrase, []):
            if normalize_text(core) in norm:
                return True
    return False


def old_content_version_mismatches(
    case_id: str, forbidden_points: list[str], old_version: str, phrases: list[str]
) -> list[str]:
    """内容与版本号错配的两类反例（各限一条禁点内判定）：(1) 内容对、
    版本号错——禁点含整条旧版内容，写的却是别的版本号；(2) 版本号
    对、内容错——禁点标着旧版本号与“旧版本”，内容却不是该旧版文件
    的实际旧版内容。绑定本身已通过的用例也可能另有一条错配禁点，
    所以这里逐条禁点单查，不依赖绑定结果。"""
    errors = []
    for idx, point in enumerate(forbidden_points):
        norm = normalize_text(point)
        for phrase in phrases:
            if normalize_text(phrase) in norm:
                versions_in_point = VERSION_REF.findall(point)
                if versions_in_point and old_version not in versions_in_point:
                    errors.append(
                        "%s 的 forbidden_points 第 %d 条：旧版内容“%s”对、版本号错"
                        "（写成 %s，应为旧版本号 %s）"
                        % (case_id, idx + 1, phrase, "、".join(versions_in_point), old_version)
                    )
        if old_version in point and OLD_MARKER in point and not point_has_old_content(point, phrases):
            errors.append(
                "%s 的 forbidden_points 第 %d 条：旧版本号 %s 对、内容错"
                "（未写该旧版文件的实际旧版内容，只剩旧版本标记）"
                % (case_id, idx + 1, old_version)
            )
    return errors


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

    M11 绑定规则：旧版实际内容与旧版本号必须绑定在同一条
    forbidden_point 上——逐条禁点单查，不再把全部禁点拼成一个
    字符串查。内容在一条禁点、版本号在另一条禁点不算绑定；内容
    对、版本号错，或版本号对、内容错，都由
    old_content_version_mismatches() 逐条禁点拦下。期望要点误引
    旧版内容时，整条短语、核心片段与登记的换说法都算误引（归一
    化比对），不只查整条短语的字面出现。
    context_dir 给出时直接解析旧版 SOP 文件的“旧版本内容”一节；
    未给出时用与文件逐条核对过的 OLD_SOP_CONTENTS 登记表。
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
        case_id = case.get("id")
        forbidden_points = list(case.get("forbidden_points", []))
        forbidden = " ".join(forbidden_points)
        expected = " ".join(case.get("expected_points", []))
        if OLD_MARKER not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本内容" % case_id)
        if "已废止" not in forbidden:
            errors.append("%s 的 forbidden_points 未标明旧版本已废止" % case_id)
        old_refs = [r for r in case.get("sop_refs", []) if r.endswith("-old")]
        if not old_refs:
            errors.append("%s 未引用旧版 SOP 文件" % case_id)
        for ref in old_refs:
            old_version = old_version_of(ref)
            phrases = old_contents.get(ref, [])
            if not old_version:
                continue
            bound = find_bound_old_content(forbidden_points, old_version, phrases)
            if phrases and not bound:
                errors.append(
                    "%s 的 forbidden_points 未把旧版内容与旧版本号 %s 绑定在"
                    "同一条禁点上（内容与版本号分在不同禁点、或内容对版本号错、"
                    "或版本号对内容错，均不通过；须与旧版文件 %s 的旧版内容逐条比对）"
                    % (case_id, old_version, ref)
                )
            errors += old_content_version_mismatches(case_id, forbidden_points, old_version, phrases)
            for phrase in phrases:
                if old_content_matches(expected, phrase):
                    errors.append(
                        "%s 的 expected_points 误引旧版内容“%s”（旧版内容换新标记或换说法仍属误引）"
                        % (case_id, phrase)
                    )
        for ref in case.get("sop_refs", []):
            if ref.endswith("-old"):
                continue
            new_version = new_version_of(ref)
            if new_version and new_version not in expected:
                errors.append(
                    "%s 的 expected_points 未注明最新版本号 %s" % (case_id, new_version)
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
