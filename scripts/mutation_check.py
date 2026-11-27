#!/usr/bin/env python3
"""变异自证：七相变异各应让目标测试变红，证明测试真能抓住回归。

只认目标断言的失败（检查失败测试名），不只看退出码。
变异在临时复制目录里做，原仓文件只读；原文件 SHA256 未变后重跑全量 pytest。
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_FILES = [
    ROOT / "src" / "sop_eval" / "cases.py",
    ROOT / "src" / "sop_eval" / "lint.py",
    ROOT / "src" / "sop_eval" / "pii.py",
    ROOT / "src" / "sop_eval" / "runner.py",
]
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "evidence", "reports"}

MUTATIONS = [
    {
        "id": "M1",
        "file": "src/sop_eval/cases.py",
        "old": "    return {cat: counts.get(cat, 0) for cat in CATEGORIES}",
        "new": "    dist = {cat: counts.get(cat, 0) for cat in CATEGORIES}\n    dist[\"direct\"] += dist[\"version_diff\"]\n    dist[\"version_diff\"] = 0\n    return dist  # MUTATION M1: version_diff counted as direct",
        "tests": ["tests/test_ac1_count_distribution.py"],
        "must_fail": ["test_distribution_matches_spec", "test_stats_script_matches_spec"],
    },
    {
        "id": "M2",
        "file": "src/sop_eval/lint.py",
        "old": "    errors = []\n    version_cases = [c for c in cases if c.get(\"category\") == \"version_diff\"]",
        "new": "    return []  # MUTATION M2: version forbidden check skipped",
        "tests": ["tests/test_ac3_version_forbidden.py"],
        "must_fail": ["test_version_forbidden_check_flags_missing_marker"],
    },
    {
        "id": "M3",
        "file": "src/sop_eval/runner.py",
        "old": "    passed = (\n        not missing\n        and not hit_forbidden\n        and not hit_old_content\n        and not hit_amount\n        and not step_order_violation\n    )",
        "new": "    passed = True  # MUTATION M3: score always passes",
        "tests": ["tests/test_ac4_eval_run.py"],
        "must_fail": ["test_score_case_fails_when_forbidden_hit"],
    },
    {
        "id": "M4",
        "file": "src/sop_eval/runner.py",
        "old": "    passed = (\n        not missing\n        and not hit_forbidden\n        and not hit_old_content\n        and not hit_amount\n        and not step_order_violation\n    )",
        "new": "    passed = not missing and not hit_forbidden  # MUTATION M4: step-order/amount checks skipped",
        "tests": ["tests/test_ac4_eval_run.py"],
        "must_fail": [
            "test_score_case_fails_when_answer_steps_out_of_order",
            "test_score_case_fails_when_answer_contains_amount",
        ],
    },
    {
        "id": "M5",
        "file": "src/sop_eval/lint.py",
        "old": "            if phrases and not bound:",
        "new": "            if False:  # MUTATION M5: old-content binding comparison skipped",
        "tests": ["tests/test_ac3_version_forbidden.py"],
        "must_fail": ["test_version_forbidden_check_flags_split_content_and_version"],
    },
    {
        "id": "M6",
        "file": "src/sop_eval/runner.py",
        "old": "    hit_old_content = old_content_hits(case, answer)",
        "new": "    hit_old_content = []  # MUTATION M6: old-content core detection skipped",
        "tests": ["tests/test_ac4_eval_run.py"],
        "must_fail": ["test_score_case_fails_when_answer_contains_only_part_of_old_content"],
    },
    {
        "id": "M7",
        "file": "src/sop_eval/lint.py",
        "old": "    所以这里逐条禁点单查，不依赖绑定结果。\"\"\"\n    errors = []",
        "new": "    所以这里逐条禁点单查，不依赖绑定结果。\"\"\"\n    return []  # MUTATION M7: content/version mismatch checks skipped\n    errors = []",
        "tests": ["tests/test_ac3_version_forbidden.py"],
        "must_fail": [
            "test_version_forbidden_check_flags_content_right_version_wrong",
            "test_version_forbidden_check_flags_version_right_content_wrong",
        ],
    },
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_tree(dest: Path) -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def run_pytest(cwd: Path, tests: list[str]) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(cwd / "src")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"] + tests,
        cwd=cwd, capture_output=True, text=True, env=env, timeout=300,
    )
    return proc.returncode, proc.stdout + proc.stderr


def main() -> int:
    before = {path: sha256(path) for path in SRC_FILES}
    tmp_raw = os.environ.get("TMPDIR", "").strip()
    tmp_base = Path(tmp_raw) if tmp_raw else Path.home() / ".cache" / "clawhunt-tmp"
    tmp_base.mkdir(parents=True, exist_ok=True)
    for mutation in MUTATIONS:
        work = Path(tempfile.mkdtemp(prefix="sop-eval-mut-", dir=str(tmp_base)))
        try:
            copy_tree(work)
            target = work / mutation["file"]
            text = target.read_text(encoding="utf-8")
            assert mutation["old"] in text, "%s：变异锚点未找到" % mutation["id"]
            target.write_text(text.replace(mutation["old"], mutation["new"], 1), encoding="utf-8")
            code, output = run_pytest(work, mutation["tests"])
            if code == 0:
                print("%s FAIL：变异后测试仍全过，未能变红" % mutation["id"])
                print(output[-2000:])
                return 1
            missing = [name for name in mutation["must_fail"] if name not in output]
            if missing:
                print("%s FAIL：目标测试未变红：%s" % (mutation["id"], missing))
                print(output[-2000:])
                return 1
            print("%s PASS：目标测试变红（%s）" % (mutation["id"], "、".join(mutation["must_fail"])))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    after = {path: sha256(path) for path in SRC_FILES}
    if before != after:
        print("FAIL：原文件 SHA256 已变")
        return 1
    code, output = run_pytest(ROOT, ["tests"])
    if code != 0:
        print("FAIL：恢复后全量 pytest 未通过")
        print(output[-2000:])
        return 1
    print("原文件 SHA256 未变，重跑 pytest 全过")
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
