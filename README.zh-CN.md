# TraceScope

[English](README.md) · [Agent 工作流](SKILL.md) · [分析口径](references/playbook.md) · [模拟样例](examples/)

## 为什么任务用了 10 秒，所有步骤加起来却有 28.8 秒？

把嵌套、并行和重试放回同一条时间线，区分总时长、子调用覆盖时间和节点自身耗时。

![两个直接子任务分别运行 7 秒与 6 秒，重叠 4 秒，覆盖 9 秒。另有两次读取嵌套在第一个任务里。根任务剩下的 1 秒可能在等待，也可能缺少埋点。](docs/preview.svg)

两个直接子任务分别运行 7 秒与 6 秒，重叠 4 秒，覆盖 9 秒。另有两次读取嵌套在第一个任务里。根任务剩下的 1 秒可能在等待，也可能缺少埋点。

## 无需 Python 即可体验

**浏览器使用** · [下载项目](https://github.com/penghuihou8-afk/tracescope/archive/refs/heads/main.zip) 解压后用浏览器打开 `lab.html`。导入标准 Span 数组，按深度或错误筛选。切换视图不会改变整体耗时口径。所有示例均为模拟数据。可用 Print report 另存为 PDF。

**用 Agent 调用** · 可选用 [Skills CLI](https://github.com/vercel-labs/skills) 或下方手动方式。

```sh
npx skills add penghuihou8-afk/tracescope
```

在 Codex 中试试下面的提示词。Claude Code 可用 `/tracescope` 加上相同的请求。

> $tracescope 帮我拆解这条 Trace。哪些操作同时发生，错误是否恢复，优先验证哪段耗时？

<details><summary>手动安装、更新与移除</summary>

将包含 SKILL.md 的解压目录整体复制到下列项目路径之一，按下表命名，保留脚本和参考资料。

| Client | Project folder |
| --- | --- |
| Codex | `.agents/skills/tracescope/` |
| Claude Code | `.claude/skills/tracescope/` |

开启新会话，查看技能列表并试用。更新前比对本地修改，卸载时将该目录移出技能路径。其他客户端请按其官方目录结构操作。

</details>

## 选择场景

| 任务 | 交付内容 |
| --- | --- |
| 单条慢任务 | 拆解总时长、重叠与自身耗时。 |
| 版本对比 | 按操作名比较自身耗时变化与总时长。 |
| 用量复盘 | 查看显式重试、Token 和可选的统一单价估算。 |

## 复现分析

如需精确计算，在项目根目录用 Python 3.9 以上运行。输出路径需为新文件。

```sh
python3 scripts/analyze.py --demo --html report.html --json report.json
python3 scripts/analyze.py examples/run.json --before examples/baseline.csv --html comparison.html
python3 scripts/analyze.py examples/agent.jsonl --anonymous --rates 1 2 --json usage.json
python3 -B -m unittest -v
```

浏览器和脚本都在本地处理数据。简单场景可交给 Agent 直接在对话中分析。脚本单文件上限为 32 MB，交互页支持 2 MB 以内的文本，可重置示例。

## 适用范围与隐私

CSV、JSONL、JSON 使用统一毫秒时钟。OTLP JSON 仅处理单条 Trace 的时间和错误。示例单价为虚构的每百万 Token 美元价格。需先排除父级汇总重复计费。嵌套关系不足以确认关键路径。

请使用脱敏输入。托管 Agent 可能按自身策略处理上下文。分享前检查报告。客户端安装路径提供给使用者自行验证。

[Evaluation cases](docs/evaluation.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md)
