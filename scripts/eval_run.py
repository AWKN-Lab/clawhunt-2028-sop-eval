#!/usr/bin/env python3
"""eval-run：用 echo mock 跑通评测并生成报告（reports/eval-report.json 与 .md）。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_eval.runner import run_eval

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description="eval-run (echo mock)")
    parser.add_argument("--report", default=str(ROOT / "reports" / "eval-report.json"))
    args = parser.parse_args()
    report = run_eval(ROOT, Path(args.report))
    md_path = Path(args.report).with_suffix(".md")
    lines = ["# eval-run 报告（echo mock）", "",
             "- 评测集：staff_assistant.sop_qa",
             "- 总数：%d 条" % report["total"],
             "- 通过：%d 条" % report["passed"],
             "- 未通过：%d 条" % report["failed"],
             "- 通过率：%.1f%%" % (report["pass_rate"] * 100), "",
             "## 按分类", ""]
    for category, bucket in report["by_category"].items():
        lines.append("- %s：%d / %d 通过" % (category, bucket["passed"], bucket["total"]))
    lines += ["", "## 说明", "",
              "echo mock 以 expected_points 拼成的答案模拟一次按期望要点回答的调用；",
              "评分检查四项：期望要点是否都在答案里、forbidden_points 是否都不在",
              "答案里、多步骤回答的步骤号是否按顺序出现、回答正文是否含金额数字。",
              "forbidden 检查除整条禁点文字外，另对旧版实际内容做归一化核心片段",
              "比对：回答只出现旧版内容的一部分或换说法写出，仍算命中旧版内容。",
              "本报告的通过率是 echo mock 下的规则评分通过率，不是真实模型准确率；",
              "真实被测工具接入时把 mock_answer 换成真实调用后须重跑，评分函数不变。", ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print("EVAL-RUN: %d / %d 通过，通过率 %.1f%%" % (report["passed"], report["total"], report["pass_rate"] * 100))
    print("报告：%s" % args.report)
    print("报告：%s" % md_path)
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
