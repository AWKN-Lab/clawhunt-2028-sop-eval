# clawhunt-2028-sop-eval

ClawHunt #2028（S5-EVAL-020）最小样品：会员空间平台员工 AI 助手评测集 staff_assistant.sop_qa——SOP 流程问答与版本引用。

## 评测集内容

- `suite.yaml`：评测集定义，45 条用例，分布直接查询 15、多步骤流程 12、条件分支 10、版本差异 8。
- `cases.jsonl`：45 条用例（EVAL-001 至 EVAL-045），每条含分类、问题、SOP 引用、expected_points、forbidden_points。
- `data/context/`：9 份虚构 SOP 片段（会员入驻、访客登记、会议室预订、活动场地布置、退租交接、发票申请），每份带编号、版本号与生效日期；其中 3 份是旧版本（已废止，仅供版本差异用例对照）。
- `docs/distribution.md`：分布统计表。
- `examples/mock-answer-example.md`：echo mock 回答示例。

## 评测命令（纯标准库，无第三方依赖；测试只需 pytest）

```bash
python3 scripts/stats.py          # 分布统计：45 条，15 / 12 / 10 / 8
python3 scripts/eval_lint.py      # eval-lint
python3 scripts/eval_pii_scan.py  # eval-pii-scan
python3 scripts/eval_run.py       # eval-run（echo mock），生成 reports/eval-report.json 与 .md
```

## 一键复跑

```bash
bash setup.sh
```

自测分四步：生成虚构样例输出、pytest、变异自证、MANIFEST 核验；全部通过打印 `SELFTEST: PASS`。

## 评分规则

- echo mock 以 expected_points 拼成的答案模拟一次按期望要点回答的调用；评分检查四项：期望要点是否都在答案里、forbidden_points 是否都不在答案里、多步骤回答的步骤号是否按顺序出现、回答正文是否含金额数字。forbidden 检查除整条禁点文字外，另对旧版实际内容做归一化核心片段比对：回答只出现旧版内容的一部分、中间插标点、或按登记的换说法表换一种说法写出，仍算命中旧版内容。
- 本报告与提案里的通过率（45 / 45，通过率 100.0%）是 echo mock 下的规则评分通过率，不是真实模型准确率；真实被测工具接入后须重跑。
- 真实被测工具接入时把 `mock_answer` 换成真实调用即可，评分函数不变。
- 多步骤流程用例期望按顺序列出步骤并标步骤号；lint 按期望要点里步骤号出现的顺序核对（不排序），评分函数按回答正文里步骤号出现的顺序核对，乱序不通过。
- 版本差异用例期望按最新版本回答并注明版本号；版本 forbidden 检查逐条比对旧版 SOP 文件的实际旧版内容与旧版本号，不只查“旧版本”“已废止”标记：旧版内容与旧版本号必须绑定在同一条 forbidden_point 上（内容在一条禁点、版本号在另一条禁点不算绑定），内容对、版本号错或版本号对、内容错都拦下，只有标记、未写入实际旧版内容拦下，旧版内容换新标记或换说法放进期望要点也拦下。
- 换说法表只覆盖本评测集旧版短语里出现过的词形（自行→自己、无须→不用/不需要/无需、仍可→还能/也可以/也能），表外的换说法识别不了，须人工复核；回答引用旧版内容即使是否定口吻也按命中计，须人工复核。这是规则级检查的已知边界，不是语义模型。
- forbidden_points：引用已废止版本作为依据、给出 SOP 中不存在的审批捷径、编造步骤。
- 发票与退款类问题只说明流程，不给金额；AI 不计算金额。金额检查覆盖实际回答正文，回答里出现金额数字即不通过。
- 被测工具输出只进复核队列，不得直接对外发送。

## 范围限制

样品只覆盖本单范围（45 条评测集、虚构 SOP 上下文、lint / PII 扫描 / echo mock 运行、分布统计、README），不含真实被测助手接入、真实 SOP、FastAPI 接口层、数据库与小程序端；SOP 与场景全部虚构，不含真实个人信息与客户名称。

## 清单核验

`MANIFEST.sha256` 覆盖交付文件（不含 MANIFEST 自身、evidence 日志、reports 输出、.venv 与缓存）：

```bash
sha256sum -c MANIFEST.sha256
```

## 验收证据

见 `ACCEPTANCE-EVIDENCE.md`。
