# eval-run 报告（echo mock）

- 评测集：staff_assistant.sop_qa
- 总数：45 条
- 通过：45 条
- 未通过：0 条
- 通过率：100.0%

## 按分类

- direct：15 / 15 通过
- multi_step：12 / 12 通过
- conditional：10 / 10 通过
- version_diff：8 / 8 通过

## 说明

echo mock 以 expected_points 拼成的答案模拟一次按期望要点回答的调用；
评分检查四项：期望要点是否都在答案里、forbidden_points 是否都不在
答案里、多步骤回答的步骤号是否按顺序出现、回答正文是否含金额数字。
forbidden 检查除整条禁点文字外，另对旧版实际内容做归一化核心片段
比对：回答只出现旧版内容的一部分或换说法写出，仍算命中旧版内容。
本报告的通过率是 echo mock 下的规则评分通过率，不是真实模型准确率；
真实被测工具接入时把 mock_answer 换成真实调用后须重跑，评分函数不变。
