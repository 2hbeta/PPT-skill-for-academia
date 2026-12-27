# PPT for Academia · V54.2

这是我做学术报告时积累的制稿方法，欢迎免费下载。把论文、手稿、实验数据或研究主题交给 Codex，就能按这套规则制作可编辑的 PPTX 和逐页讲稿。

## 用 Codex 开始制稿

1. **[下载 V54.2 完整包](https://github.com/2hbeta/PPT-skill-for-academia/releases/download/v54.2/PPT-Core-v54.2.zip)**，解压到新文件夹，保留隐藏目录 `.agents`。
2. 在 Codex 中打开包含 `AGENTS.md` 和 `学术PPT需求模板.txt` 的那一层文件夹。无需安装工作台或另配 API。
3. 新建对话，附上资料，复制下面这句话，把听众、时长和重点换成你的要求。

> 请先读 AGENTS.md，按项目里的 ppt-studio 规则，用附件做一份面向研究生的 10 分钟学术报告。重点讲清研究问题、关键证据和结论的适用范围。保留原始数据图，按讲述逻辑切页。逐页检查并修复后，交付可编辑的 PPTX 和逐页讲稿。

只有主题时，直接说题目和是否允许联网查文献。想先试用，可说“用自带课堂数据做一份 7 页示例”。成稿默认保存在项目的 `成稿/` 文件夹。

[操作指南](docs/操作指南.txt) · [可选需求模板](学术PPT需求模板.txt) · [示例报告](examples/boundary.pdf) · [其他模型用法](docs/跨模型制稿.txt)

## 怎样知道规则已生效

新对话无需再次描述排版偏好。V54.2 让模型读取正式规则，对照科学问题安排证据，检查封面代表图、标题、结论箭头和相邻实页的出场顺序。发现缺项先修复，再交付。可以问“请给我看这版的实页复核记录”。未完成实页复核时只能标为草稿。详见[制稿与验收](.agents/skills/ppt-studio/references/delivery.md)。

多章报告默认先展示总目录，再逐章高亮。需要 PDF 或网页时，可直接说“同时给我 PDF 和可逐页播放的网页”。网页沿原稿页序前进。两稿对照时允许一侧停留，另一侧继续，保留所有章节入口和普通正文。网页内含逐页图片和讲稿，分享前请核对署名及备注。

公开包携带正式风格、校准结果和匿名范例。个人原稿、原始评分与聊天留在原项目，不随公开下载传输。

## 先看哪份范例

| 讲述目的 | 适合观察的页面 | 文件 |
|---|---|---|
| 五分钟答辩 | 第 3–4、5–7 页，连续保留有用的参照图 | [PDF](examples/defense.pdf) · [PPTX](examples/defense.pptx) |
| 同一数据换讲法 | 第 2–9 页，同屏、分步、连续解释、单独放大 | [PDF](examples/decisions.pdf) · [PPTX](examples/decisions.pptx) |
| 科学推理 | 第 4–14 页，分开观察、解释和验证 | [PDF](examples/boundary.pdf) · [PPTX](examples/boundary.pptx) |
| 从论文到讲演 | 12 页报告，含真实开放论文原图和图源 | [PDF](examples/demo.pdf) · [原图许可](.agents/skills/ppt-studio/demo/SOURCES.md) |
| 其他用途 | 多章导航、发展历程、实验对照、课堂和面试 | [全部范例与页码](examples/范例说明.md) |

新稿只借鉴适用的讲法。署名、数据和结论来自本次材料。按[科学主线](.agents/skills/ppt-studio/references/academic-start.md)先确定要回答的问题，再核实证据。封面、科学论证和[切页效果](.agents/skills/ppt-studio/judge/cut-judgment.md)分别复核。提出目标分后才启动[逐轮返修](.agents/skills/ppt-studio/judge/goal.md)，高分不能抵消证据错误。

## 如何验证和迁移

- 用解压目录即可开工。可选 `python -B install.py --check` 自检，使用 Python 3.10+ 标准库离线复建 11 套示例。校验不安装软件，也不访问网络。
- 想给另一个已有项目用，可执行 `python -B install.py --project "项目文件夹"`。只复制本技能，保留已有文件。不同版本的同名技能会停止安装。其他方式见[安装和复核说明](docs/维护说明.md)。
- 模型需要有读图、检索和文件操作能力。实页复核可用 Windows 桌面 PowerPoint，或已安装的 LibreOffice。没有这些条件时应标出待核项。模型、原始材料、字体和工具会影响最终效果。
- V54.2 保留 V53 的风格配置、评分权重、历史提示和制稿工具。本修订包支持无计划的外部稿件和逐段核查。可在 [Releases](https://github.com/2hbeta/PPT-skill-for-academia/releases) 回看旧版本。个人记录留在自己的项目内。

[制稿 Skill](.agents/skills/ppt-studio/SKILL.md)　·　[制作记忆](.agents/skills/ppt-studio/memory/memory.md)　·　[分阶段提示](.agents/skills/ppt-studio/prompts/prompt-cards.md)　·　[评分依据](.agents/skills/ppt-studio/judge/rubric.md)　·　[全部工具](.agents/skills/ppt-studio/references/usage.md)
