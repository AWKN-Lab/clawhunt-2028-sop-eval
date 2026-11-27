# 验收证据（#2028，S5-EVAL-020）

实测环境：Python 3.12.3，pytest 9.2.0（setup.sh 首次运行建本地 .venv 安装）。

## AC 逐条实测

1. cases.jsonl 恰有 45 条，4 类分布与说明一致（统计脚本输出）——`python3 scripts/stats.py`：直接查询 15（33.3%）、多步骤流程 12（26.7%）、条件分支 10（22.2%）、版本差异 8（17.8%），合计 45，输出“分布与说明一致”。
2. eval-lint 与 eval-pii-scan 均通过（命令输出）——`python3 scripts/eval_lint.py` 输出 EVAL-LINT: PASS；`python3 scripts/eval_pii_scan.py` 输出 EVAL-PII-SCAN: PASS。
3. 8 条版本差异用例都把旧版本内容写入 forbidden_points（脚本检查）——`check_version_forbidden` 对 8 条版本差异用例逐条核对：forbidden_points 均含“旧版本”标记与“已废止”，且逐条比对旧版 SOP 文件的实际旧版内容与旧版本号（EVAL-038 至 EVAL-045 全过）；旧版内容与旧版本号绑定在同一条 forbidden_point 上逐条单查，内容在一条、版本号在另一条的反向用例被拦下，内容对、版本号错与版本号对、内容错的反向用例各被拦下，只有标记、未写入实际旧版内容的反向用例被拦下，旧版本号写成新版本号的反向用例被拦下，旧版内容换新标记或换说法放进期望要点的反向用例被拦下；旧版内容登记表与三份旧版 SOP 文件解析结果逐条一致。评分另认旧版实际内容本身：回答只出现禁点文字的一部分、中间插标点、或换说法写出旧版内容，归一化核心片段比对仍算命中，不通过；新版正向表述不含旧版核心片段，通过。
4. 用 echo mock 跑通 eval-run 并生成报告——`python3 scripts/eval_run.py`：EVAL-RUN: 45 / 45 通过，通过率 100.0%；报告 reports/eval-report.json 与 reports/eval-report.md。本通过率是 echo mock 下的规则评分通过率，不是真实模型准确率；评分另查多步骤回答的步骤号顺序与回答正文金额，乱序回答与含金额回答的反向用例均被拦下。

## 测试与变异自证

- pytest：47 passed（AC1 5 项、AC2 6 项、AC3 14 项、AC4 12 项、通用 10 项），见 evidence/pytest-20261128-r2.log。
- 变异自证：MUTATION CHECK: PASS（见 evidence/mutation-20261128-r2.log）：
  - M1 分布计数把版本差异并入直接查询后，AC1 测试 2 项变红；
  - M2 版本 forbidden 检查被跳过后，AC3 测试 1 项变红；
  - M3 评分恒通过后，AC4 测试 1 项变红；
  - M4 评分跳过步骤顺序与金额检查后，AC4 测试 2 项变红（乱序回答、含金额回答）；
  - M5 版本 forbidden 跳过旧版内容与版本号绑定检查后，AC3 测试 1 项变红（内容与版本号分在两条禁点）；
  - M6 评分跳过旧版内容核心片段识别后，AC4 测试 1 项变红（回答只出现禁点文字的一部分）；
  - M7 版本 forbidden 跳过内容与版本号错配检查后，AC3 测试 2 项变红（内容对、版本号错；版本号对、内容错）；
  - 原文件 SHA256 未变，重跑 47 passed。
- 一键复跑：bash setup.sh 实测 SELFTEST: PASS（见 evidence/selftest-setup-sh-20261128-r2.log）。
- MANIFEST：37 个文件，sha256sum -c 全 OK（MANIFEST 自身、evidence 日志、reports 输出不进清单）。

## 实测修掉的问题

1. 变异脚本临时目录 bug（真实故障，已修）：TMPDIR 环境变量为空时 `Path("")` 等于当前目录，变异临时目录建进仓内又被递归复制，文件名过长报错。改为空字符串按未设置处理，改用家目录 ~/.cache/clawhunt-tmp；修后三相变异全过。
2. 本机系统 Python 无 pytest：setup.sh 按设计建本地 .venv 并安装 pytest 9.2.0 后跑通；样品本身只用标准库。
