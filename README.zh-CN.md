# TraceScope

[English](README.md) · [技能说明](SKILL.md) · [示例文件](examples/)

TraceScope 把一次 Agent 任务里的模型调用、工具调用和重试画在同一条时间线上，帮你看清用户实际等了多久。

[这次运行](examples/run.json)从开始到结束用了 **10 秒**，日志里五段耗时加起来却有 **28.8 秒**。

![检索从第 0 秒持续到第 7 秒，模型调用从第 3 秒持续到第 9 秒。两次读取都在检索期间。](docs/preview.zh-CN.svg)

检索用了 7 秒，模型调用用了 6 秒。第 3 到第 7 秒，两者同时运行。扣掉这 4 秒，两项工作合起来占了 **9 秒**。读取失败和重试都发生在检索期间，耗时已经算在里面了。

最后 1 秒没有子调用记录。只看这份日志，还分不清程序在等待，还是有一段工作没被记录。

## 查看调用链

[下载项目](https://github.com/penghuihou8-afk/tracescope/archive/refs/heads/main.zip)，解压后打开 `lab.html`。在 **Depth** 里选 **Roots + one level**，先看两条并行分支。切回 **All levels**，就能看到检索过程中的两次读取。

## 安装 TraceScope

```sh
npx skills add penghuihou8-afk/tracescope
```

在 Codex 里附上脱敏后的调用记录，试试这个问题。

> $tracescope 找出这次任务里耗时最长的两步。它们重叠了多久？第一次读取失败后，重试成功了吗？

## 比较两次运行

在仓库根目录用 Python 3.9+ 运行以下命令，打开生成的 `comparison.html`。

```sh
python3 scripts/analyze.py examples/run.json --before examples/baseline.csv --html comparison.html
```

[上一次](examples/baseline.csv)用了 12.5 秒，这次快了 2.5 秒。旧日志没有单独记录两次读取，因此不能把检索自身耗时的变化全部归功于优化。

脚本接受 JSON、[JSONL](examples/agent.jsonl)、CSV 和单条 OTLP JSON trace。前三种格式使用毫秒时间戳，字段见 [run.json](examples/run.json)。浏览器页面读取同样结构的 JSON 数组。

[手动安装](docs/install.md#手动安装) · [分析方法](references/playbook.md) · [测试用例](docs/evaluation.md) · [贡献指南](CONTRIBUTING.md)
