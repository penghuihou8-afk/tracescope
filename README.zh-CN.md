# Agent Trace

把 Agent 的运行日志变成一份可交互的离线报告，查清时间花在哪、Token 有没有重复算，以及改动后用户要多等多久。

[English](README.md) · [打开示例报告](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html) · [安装](docs/install.md) · [数据来源](examples/public/README.md)

一次天气查询从开始到结束用了 **4.08 秒**。把日志里 12 次调用的耗时加起来，却有 **24.22 秒**。父调用已经包含子调用，再加一次就重复了。点开下图的 `Step 2`，可以看到这一步的 2.85 秒几乎都花在模型调用上。天气工具本身只用了 0.078 毫秒。

[![天气查询的调用时间线。第二步占总耗时 69.9%，右侧展示子调用覆盖和自身耗时。](docs/report.zh-CN.jpg)](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html)

把 [report.html](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html) 保存到本地，用浏览器打开。右上角可以切换两次天气查询。在「Token 与费用」里，你可以看到同一笔用量如何在 Agent、模型封装和底层调用上被记录了三次。逐层相加是 9,840，按最深层记录统计是 **3,280**。

## 什么时候用

| 你遇到的问题 | 先看哪里 |
| --- | --- |
| 检索和生成都很慢，应该先优化哪一步？ | 在调用链中选择一个步骤，模拟缩短 30%。另一条并行分支可能仍然决定结束时间。 |
| 换了框架，Token 突然涨到三倍？ | 核对父子计数和上报范围。只有知道单价且计数一致时才估算费用。 |
| 同一个工具调用了五次，都是失败重试吗？ | 异常诊断列出失败、明确关联的重试和同名重复调用，点一条就能回到时间线。 |
| 新版本平均更快，怎么还有人反馈变慢？ | 比较两批运行的中位数和 P95，回查最慢的任务，再对照成功率和用量覆盖。 |

<details>
<summary>查看 1,400 次运行的对比截图</summary>

[![按 MBPP 和 NL2Bash 分组的耗时、异常数和输出 Token 对比。](docs/compare.zh-CN.jpg)](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html)

「批量对比」使用另一份公开数据。两款 Qwen3 模型各跑了 700 道相同的题。数据集没有给出答案评分，所以成功率留空。工具出现非零退出码后，Agent 仍可能完成任务。运行环境也可能不同，不能据此给模型排综合名次。

</details>

## 输入

提供一个文件，或一个目录，目录内每个文件对应一次完整运行。可选传入旧版本作为基线。支持 JSON、JSONL、NDJSON、CSV 和单条 Trace 的 OTLP JSON。

每次调用（span）至少包含唯一字符串 `id`、开始时间 `startMs` 和结束时间 `endMs`，单位为毫秒。建议提供 `name` 和 `parentId` 还原调用树。`dependsOn` 标记依赖，`retryOf` 标记重试。可选提供状态、输入和输出 Token，以及整次任务的成功标签。详见[字段和计算方法](references/playbook.md)。

## 怎么用

```sh
npx skills add penghuihou8-afk/agent-trace
```

[安装 Skill](docs/install.md) 后，把日志路径和问题交给 Agent。

> 用 $agent-trace 比较 traces/v2 和 traces/v1。P95 变了吗？挑出新版最慢的一次，判断先优化哪个调用，给我中文报告和明细。

也可以在项目根目录运行下面的命令，使用 Python 3.9 或更新版本。输出目录必须是新目录。

```sh
python3 scripts/analyze.py examples/agent.jsonl --before examples/baseline.csv --lang zh --out local/review
```

[并行检索教学示例](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/parallel.html) 使用[模拟数据](examples/join.json)。在「优化模拟」中选择 `Retrieve`，缩短 30%。固定其他调用的启动时间时，整次任务节省 0 秒。允许后续生成沿显式依赖提前启动时，预计节省 1.2 秒。

## 输出

| 文件 | 内容 |
| --- | --- |
| `report.html` | 可切换中英文的离线报告，支持查看调用详情、修改试算参数和导出 CSV |
| `metrics.json` | 调用树、用量、依赖链、数据质量提示和分组统计 |
| `spans.csv` | 每次调用的起止偏移与耗时、子调用覆盖、重叠时间及 Token |
| `issues.csv` | 异常、重试、重复调用、计数冲突和时间越界的行号 |
| `runs.csv` | 每次运行的总耗时、标签、异常数、用量和估算费用 |
| `comparison.csv` | 各组样本量、P50、P95、成功率、均值和覆盖数 |

批量输入时，调用链和调用明细展示当前组最慢的一次，分组统计使用全部运行。每组不足 20 次不展示 P95。缺失的标签和费用留空。

分析脚本只读本地文件。对外分享前，请检查调用名、标题和时间信息。`--anonymous` 会替换调用名和标题。[隐私说明](SECURITY.md) · [复现公开案例](examples/public/README.md) · [验收用例](docs/evaluation.md)
