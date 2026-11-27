"""AC1：cases.jsonl 恰有 45 条，4 类分布与说明一致（统计脚本输出）。"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from sop_eval.cases import check_distribution, distribution, load_cases

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases.jsonl"


def test_total_is_45():
    cases = load_cases(CASES)
    assert len(cases) == 45


def test_distribution_matches_spec():
    cases = load_cases(CASES)
    assert distribution(cases) == {"direct": 15, "multi_step": 12, "conditional": 10, "version_diff": 8}
    assert check_distribution(cases) == []


def test_ids_sequential_unique():
    cases = load_cases(CASES)
    ids = [c["id"] for c in cases]
    assert ids == ["EVAL-%03d" % i for i in range(1, 46)]
    assert len(set(ids)) == 45


def test_suite_yaml_declares_same_distribution():
    text = (ROOT / "suite.yaml").read_text(encoding="utf-8")
    for key, want in (("direct", 15), ("multi_step", 12), ("conditional", 10), ("version_diff", 8)):
        match = re.search(r"^  %s: (\d+)\s*$" % key, text, re.M)
        assert match is not None, "suite.yaml 缺少 %s 声明" % key
        assert int(match.group(1)) == want


def test_stats_script_matches_spec():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "stats.py")],
                          cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "分布与说明一致" in proc.stdout
    assert "合计 | 45 |" in proc.stdout
