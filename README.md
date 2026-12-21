# PPT-Codex 学术报告制稿包

[**直接下载完整版 ZIP**](https://github.com/2hbeta/PPT-skill-for-academia/raw/refs/heads/main/PPT-Codex-v50.zip) · [中文操作指南](操作指南.txt) · [查看五分钟答辩 PDF](example/defense.pdf)

1. 完整解压 ZIP。
2. 在 Codex 里打开能看到 [操作指南.txt](操作指南.txt) 的 `PPT-Codex` 文件夹。
3. 新开对话，附上论文或数据，直接说你想做什么。下面这句可以直接复制。

```text
请读这个文件夹里的制稿规则，用我发的资料做一份给研究生讲的 10 分钟学术 PPT。保留原图，附逐页讲稿，给我可编辑的 PPTX。
```

还没有材料也能试用，发一句“请读这个文件夹，用自带资料做一份 7 页课堂示例。”即可。默认从 Codex 的回复或项目里的 `成稿` 文件夹打开结果。

**继续改稿**　上传自己的修改版，再说“以这份为准，只修订研究现状和它与展望的衔接，保留其余页面和数据”。

**读不到规则时**　让 Codex 读取本目录的 `AGENTS.md` 并自检。转给别人时发送整个 ZIP，保留里面的隐藏目录。无需预先安装技能、运行桌面工作台或另配 API 密钥。

## 模型怎样决定切页

先给出听众和目的，Codex 会看图决定是否同屏、哪张图先出现、哪张图应该原位保留。可直接说“请用我给的图做报告，按听众要读懂的内容安排切页，做完检查有没有多余的翻页或跳过的解释”。

[11 页可编辑示例](example/decisions.pptx) · [打开 PDF](example/decisions.pdf) · [正文预览](.agents/skills/ppt-studio/sequences/decisions.png) · [决策与评审规则](.agents/skills/ppt-studio/references/cut-judgment.md)

| 讲述目的 | 示例页 | 画面 |
|---|---|---|
| 快速比较同一功率下的两个读数 | 2 | A+B 同屏 |
| 先建立增益参照，再找另一条曲线的转折 | 3–4 | A → A+B |
| 解释取数区间与增益计算的关系 | 5–7 | A → A+B → C+B，C 是可编辑算式 |
| 分别读区间中点和反算误差 | 8–9 | A → B，每图独立展示 |

![从斜率对照到计算](.agents/skills/ppt-studio/sequences/handoff.png)

这四段是独立的模拟教学例子。复核时，Codex 从裁判角度连看实际画面和讲稿，指出哪项证据应该保留、合并或推迟。例如只比较终点时第 2 页同屏很合适。若要学生先预测，封面和第 2 页提前露出 B 就需要返修。只能核对文件结构时，切页评审仍标为待核。无需另配裁判 API。

## 四套匿名报告模板

按原稿的讲述顺序重建，已替换身份、题材、图表和数据。点击下表中的文件可以打开可编辑 PPTX。先看 [9 页答辩预览](.agents/skills/ppt-studio/sequences/defense.png)，演示第 5–7 页时，先保持右侧全程曲线，再保持新出现的左侧局部图，最后引入计算式。

![第 5 至 7 页](.agents/skills/ppt-studio/sequences/bridge.png)

| 模板 | 建议连看的页面 | 关注点 |
|---|---|---|
| [五分钟答辩 · 9 页](example/defense.pptx) | 3–4、5–7 | 从概念切到本研究，从观测过渡到模型 |
| [章节导航 · 15 页](example/agenda.pptx) | 2、3、6、9 和 10–11 | 章节高亮与正文切页分别安排 |
| [样品分组 · 19 页](example/sample.pptx) | 4–5、8、17 | 先建立样品参照，简单结果直接并排 |
| [曲线对照 · 15 页](example/fields.pptx) | 4–5、7–8、10–11 | 先左后合、同装置换结果 |

直接告诉 Codex “用答辩模板的讲述方式处理我的资料”。它会根据新证据重新决定是否分页。详见[八种出场方式和复核规则](.agents/skills/ppt-studio/references/sequence-guide.md)。便携包 v50 沿用学术偏好 v48 和原四维权重。模板使用匿名身份，数据均为模拟。下面的开放论文样稿保留公开学术出处。

## 直接看样稿

| 样例 | 演示 | 阅读 | 复建输入 |
|---|---|---|---|
| 12 页论文组会 | [PPTX](example/demo.pptx) | [PDF](example/demo.pdf) · [逐页讲稿](example/demo-notes.md) | [开放原图与计划](.agents/skills/ppt-studio/demo/SOURCES.md) |
| 7 页课堂模拟数据 | [PPTX](example/classroom.pptx) | [PDF](example/classroom.pdf) · [逐页讲稿](example/classroom-notes.md) | [CSV、数据图和可编辑题图](.agents/skills/ppt-studio/lab/SOURCES.md) |

## 需要跨项目使用时才安装

在可信的解压目录里使用 Python 3.10 或更新版本。Windows 常用 `python`，macOS 常用 `python3`。所有脚本均使用标准库，不用 pip。校验和安装不需要模型登录或网络。

```text
python install.py --check
python install.py --user
```

第二行仅在想让本机多个项目都能使用时运行。在 Windows 或指定了 `CODEX_HOME` 时，用 `CODEX_HOME/skills/ppt-studio`（默认 `~/.codex/skills/ppt-studio`）。其他平台默认用 `~/.agents/skills/ppt-studio`。如已有同名技能，先检查原位置。同名且内容不同就停止。安装仅复制技能目录，不改全局 AGENTS.md、模型设置或账号。

只想给一个已有项目使用，可选 `python install.py --project "项目文件夹"`。遇到同名冲突，改用独立空项目。完成后在目标目录新开会话，用 `$ppt-studio` 显式指定。若客户端不显示，请优先打开解压目录使用。参考 Codex 的 [技能目录](https://developers.openai.com/codex/skills/)、[用户目录](https://developers.openai.com/codex/config-advanced/) 与 [项目说明加载方式](https://developers.openai.com/codex/guides/agents-md/)。

## 包中有什么

| 入口 | 用途 |
|---|---|
| [可直接调用的 Skill](.agents/skills/ppt-studio/SKILL.md) | 接单、任务分流、生成、评审与返修 |
| [当前记忆](.agents/skills/ppt-studio/references/memory.md) · [17 节纠错档案](.agents/skills/ppt-studio/references/history.md) | 参考原意与失败案例，区分硬要求与轻偏好 |
| [原版学术 Skill](.agents/skills/ppt-studio/references/original-skill.md) · [叙事](.agents/skills/ppt-studio/references/science.md) | 从主旨、原始材料和科学问题出发 |
| [分阶段提示](.agents/skills/ppt-studio/references/prompt-cards.md) · [Writer / Editor](.agents/skills/ppt-studio/references/writer-editor.md) · [原始提示词索引](.agents/skills/ppt-studio/references/prompt-index.md) | 当前指令与可检索源代码片段分离。词库含校验文案，条目数不等于完整提示词数 |
| [版本与配置](.agents/skills/ppt-studio/profiles/version.json) · [评分](.agents/skills/ppt-studio/references/rubric.md) | 学术会议 v48、组会 v11、求职 v3、企业 v4 的原生配置，30 条规则、6 条学术细则和 30/30/20/20 权重 |
| [工具说明](.agents/skills/ppt-studio/references/usage.md) · [工具清单](.agents/skills/ppt-studio/profiles/tool-map.json) | 离线生成、结构检查、布局候选排序、渲染、对比与四维分数计算 |
| [案例全览](.agents/skills/ppt-studio/demo/preview.png) · [可复建计划](.agents/skills/ppt-studio/demo/plan.json) · [引用许可](.agents/skills/ppt-studio/demo/SOURCES.md) | 12 页、5 分钟、4 张开放原图、两页渐进、署名下划线与讲者备注 |
| [任务记录模板](.agents/skills/ppt-studio/templates/project.md) | 新用户可以在自己的项目积累反馈，原包保持原样 |

## 能复现到什么程度

- 制作基线为工作台 60.10.0。正式风格、讲演规则、图位排序和措辞校准参数随包提供。脚本能离线复建示例并检查每个 PPTX 部件。四份 `.pptprofile.json` 也保留工作台原生格式，可供兼容版本校验。不同版本的压缩库可能产生不同的 ZIP 字节，检查以解压后的部件为准。
- 自己做新稿时，语义理解、资料检索与读图由接收方的 Codex 和已授权工具完成。需要接收方自己的账号、可用模型和本次资料。Windows 可调用已装的桌面 PowerPoint 复核，macOS 可从 PowerPoint 导出 PDF 或用已装的 LibreOffice。字体、渲染器、资料、模型与网络权限都会影响新稿。不能承诺每次生成完全相同。
- 不带原作者私人文档、收藏、对话、数据库、个人身份、API 密钥、登录令牌、账户订阅、模型本体或办公软件。也不在接收方电脑上自动启动、训练或发布任何服务。布局策略中的参数用于候选排序。使用本包不会改变基础模型权重。
- `manifest.json` 列出发布文件的 SHA-256，技能目录另有 `integrity.json`。校验能发现缺件与改动。传输时可用另行提供的 ZIP 摘要核对完整性。请仅运行可信来源的代码。
