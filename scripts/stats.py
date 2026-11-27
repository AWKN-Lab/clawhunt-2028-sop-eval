#!/usr/bin/env python3
"""分布统计：输出 cases.jsonl 的分类分布，并与 suite.yaml 的声明分布比对。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_eval.cases import EXPECTED_DISTRIBUTION, distribution, load_cases

ROOT = Path(__file__).resolve().parent.parent
LABELS = {"direct": "直接查询", "multi_step": "多步骤流程", "conditional": "条件分支", "version_diff": "版本差异"}


def declared_distribution() -> dict[str, int]:
    text = (ROOT / "suite.yaml").read_text(encoding="utf-8")
    found: dict[str, int] = {}
    for key in EXPECTED_DISTRIBUTION:
        match = re.search(r"^  %s: (\d+)\s*$" % key, text, re.M)
        if match:
            found[key] = int(match.group(1))
    return found


def main() -> int:
    cases = load_cases(ROOT / "cases.jsonl")
    dist = distribution(cases)
    declared = declared_distribution()
    print("分类 | 条数 | 占比")
    for key in EXPECTED_DISTRIBUTION:
        print("%s | %d | %.1f%%" % (LABELS[key], dist[key], dist[key] / len(cases) * 100))
    print("合计 | %d | 100.0%%" % len(cases))
    if dist != EXPECTED_DISTRIBUTION:
        print("分布与说明不一致：%s" % dist)
        return 1
    if declared != EXPECTED_DISTRIBUTION:
        print("suite.yaml 声明分布与说明不一致：%s" % declared)
        return 1
    print("分布与说明一致：直接查询 15、多步骤流程 12、条件分支 10、版本差异 8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
