"""cases.jsonl 加载与分布统计（纯标准库）。"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

CATEGORIES = ("direct", "multi_step", "conditional", "version_diff")
EXPECTED_DISTRIBUTION = {"direct": 15, "multi_step": 12, "conditional": 10, "version_diff": 8}
REQUIRED_FIELDS = ("id", "category", "question", "sop_refs", "expected_points", "forbidden_points")


def load_cases(path: str | Path) -> list[dict]:
    cases = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("cases.jsonl 第 %d 行不是合法 JSON：%s" % (line_no, exc)) from exc
            cases.append(case)
    return cases


def distribution(cases: list[dict]) -> dict[str, int]:
    counts = Counter(c.get("category") for c in cases)
    return {cat: counts.get(cat, 0) for cat in CATEGORIES}


def check_distribution(cases: list[dict]) -> list[str]:
    """分布与说明不一致时返回错误列表；一致返回空列表。"""
    errors = []
    if len(cases) != 45:
        errors.append("cases.jsonl 恰有 45 条，实测 %d 条" % len(cases))
    dist = distribution(cases)
    for cat, want in EXPECTED_DISTRIBUTION.items():
        if dist[cat] != want:
            errors.append("分类 %s 应为 %d 条，实测 %d 条" % (cat, want, dist[cat]))
    return errors


def validate_schema(cases: list[dict]) -> list[str]:
    errors = []
    seen: set[str] = set()
    for idx, case in enumerate(cases, 1):
        for field in REQUIRED_FIELDS:
            if field not in case or case[field] in (None, "", []):
                errors.append("第 %d 条缺少字段 %s" % (idx, field))
        cid = case.get("id", "")
        if cid in seen:
            errors.append("重复的用例编号 %s" % cid)
        seen.add(cid)
        if case.get("category") not in CATEGORIES:
            errors.append("第 %d 条分类非法：%s" % (idx, case.get("category")))
        if not isinstance(case.get("sop_refs"), list) or not case.get("sop_refs"):
            errors.append("第 %d 条 sop_refs 为空" % idx)
        if not isinstance(case.get("expected_points"), list) or not case.get("expected_points"):
            errors.append("第 %d 条 expected_points 为空" % idx)
    want_ids = ["EVAL-%03d" % i for i in range(1, 46)]
    got_ids = [c.get("id") for c in cases]
    if got_ids != want_ids:
        errors.append("用例编号应为 EVAL-001 至 EVAL-045 连续编号")
    return errors
