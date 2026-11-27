#!/usr/bin/env python3
"""eval-lint：对评测集做静态检查；全部通过打印 EVAL-LINT: PASS，否则列出错误并退出 1。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_eval.lint import run_lint

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    errors = run_lint(ROOT)
    if errors:
        print("EVAL-LINT: FAIL (%d 项)" % len(errors))
        for error in errors:
            print("  - %s" % error)
        return 1
    print("EVAL-LINT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
