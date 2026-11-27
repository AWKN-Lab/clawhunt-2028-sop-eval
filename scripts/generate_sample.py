#!/usr/bin/env python3
"""生成虚构样例输出：跑 eval-run（echo mock）并打印报告摘要。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "eval_run.py")],
                          cwd=ROOT, capture_output=False)
    if proc.returncode != 0:
        print("ERROR: 样例生成（eval-run）未通过")
        return 1
    print("样例输出已生成：reports/eval-report.json、reports/eval-report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
