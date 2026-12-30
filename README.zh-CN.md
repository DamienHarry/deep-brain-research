# Deep Brain Research · 双模型文献复核

**四个不同的引用编号，为什么去掉一篇文献，两份草稿都少一条来源？**

[打开中文交互报告](https://damienharry.github.io/DamienHarry/projects/deep-brain-research/examples/overlap.html#zh) · [示例输入](example-overlap.json) · [下载源码](https://github.com/DamienHarry/deep-brain-research/archive/refs/heads/main.zip) · [English](README.md)

点击「显示最小组合」，两份草稿的来源数都从 2 降到 1。点「全部恢复」后单独移除第二行，只有第一份草稿低于下限。

[![第一行的 S1 和 S4 指向同一个 DOI。移除这行后，双方都只剩一组。](examples/overlap-zh.png)](https://damienharry.github.io/DamienHarry/projects/deep-brain-research/examples/overlap.html#zh)

示例中第一份草稿写了 `[S1]` 和 `[S2]`，第二份写了 `[S3]` 和 `[S4]`。S1 保存的是 DOI 字符串，S4 保存的是同一 DOI 的链接。四个编号只对应三个 DOI。每份至少需要两个时，三种单篇移除方案里，只有这一种会让双方同时低于下限。示例中的草稿均为手写，编号和实验记录均为虚构。

## 离线运行

使用 Python 3.8 或更高版本。在解压后的目录中运行以下命令，无需密钥或额外依赖。

```sh
python research.py overlap example-overlap.json --minimum 2 --labels --zh
python research.py overlap example-overlap.json --minimum 2 --zh --html report.html
```

打开 `report.html`，即可离线逐行移除或恢复来源。在多个同样小的组合之间可以切换。请使用新的文件名，程序拒绝覆盖已有文件。

换成自己的数据时，可以提供完整的 `review` 或 `replay` 结果。若证据包和回答分开保存，把两个路径依次传入。

```sh
python research.py overlap saved-review.json --minimum 2 --drop 1 --check
python research.py overlap evidence.json answers.json --labels --zh
```

- `--minimum` 设置每份草稿至少需要多少个有摘录的 DOI 分组，可选 1 至 12，默认 1。`--drop` 设置允许移除的分组数，范围为 0 至 12，默认 1。
- `--check` 会在以下任一情况返回 1。草稿的引用存在未解决问题，至少一份起初就达不到下限，或在限制内能让两份草稿同时低于下限。单独移除后只影响一份草稿时，联合检查本身仍可通过。
- 输入或输出错误返回 2。其他正常情况返回 0。即使检查返回 1，也会生成所请求的报告。
- 默认输出 JSON。`--text` 显示英文简报，`--zh` 显示中文简报，并让新生成的网页以中文打开。`--labels` 增加已计入来源的 S 编号。
- 互评读过对方的回答，不能为初稿增加来源。仅核对带方括号的独立编号，例如 `[S1][S2]`。相同编号重复出现只计一次。仅有元数据、无可用 DOI、编号未知的引用都不会增加有效分组数。合并写成 `[S1,S2]` 会触发提醒。不能识别所有引用格式。
- 文件会省略问题、标题、摘录、草稿、文件路径和 DOI 原文。分组关系和可选的引用编号仍可能暴露信息，请在分享前复查。完整互审若包含 `"teaching_example": true`，报告会标为手写教学示例。

工具只在本机按 DOI 字符串分组，不联网验证标识是否存在。不同 DOI 也可能对应同一批实验或论文的不同版本。计数无法证明结论正确，也不能证明两份研究相互独立。[支持的 DOI 形式、字段含义及复现方式](OVERLAP.md)

## 检索、互评与复核

```sh
python research.py inspect example.json
python research.py plan example.json
python research.py replay example.json example-answers.json --check
```

以上操作完全离线。`plan` 展示将发送哪些字段，`replay` 从文字重新提取编号。旧示例特意保留了缺失引用 S9，因此最后一条命令返回 1。示例里的两条课堂记录没有 DOI，可用于核对引用编号。

`search` 会向 Crossref 发送检索词。`review` 会向 DeepSeek 与 Kimi 发送问题、证据和对方的草稿，共四次请求，可能产生费用。按[英文说明](README.md#live-peer-review)设置本地环境变量，请勿把密钥写入数据、报告或代码。在线回答需人工复核。

## 检查实现

```sh
python -B -m unittest -v
python -B examples/check_overlap.py
```

第二条命令用组合数独立复算 12 个来源以内的所有集合大小与重叠情况，覆盖 5,460 种组合和下限设置、7,766,004 种移除选择。
