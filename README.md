# PPT for Academia · V54
欢迎大家免费下载。这个PPT是我个人喜欢的做学术PPT的思路。希望大家能够受益。

用论文、手稿、实验数据或一个研究主题做学术报告。保留原始证据，交付可编辑的 PPTX 和逐页讲稿。已有稿件也可以只评审、只修指定几页，或比较改稿。

**[下载完整包](https://github.com/2hbeta/PPT-skill-for-academia/releases/download/v54/PPT-Core-v54.zip)**　·　[先看 16 页报告](examples/boundary.pdf)　·　[看四种切页](examples/decisions.pdf)　·　[其他模型用法](docs/跨模型制稿.txt)

## 三步开始

1. 完整解压下载包。也可用 GitHub 的 Code → Download ZIP。两种方式任选一种，都要保留隐藏目录 `.agents`。
2. 用 Codex 打开能同时看到 `AGENTS.md` 和 `学术PPT需求模板.txt` 的文件夹。无需先安装工作台或配置额外的 API。
3. 新建对话，附上这次的资料，直接说要给谁讲、讲多久和希望听众理解什么。

> 请读这个项目的制稿规则。用附件做一份给研究生讲的学术报告，保留原始数据图，区分实验观察和机制解释。按读图需要决定切页，渲染并检查实页后交付可编辑的 PPTX 和逐页讲稿。

只有主题也可以开始。想多给些信息可填[七项需求模板](学术PPT需求模板.txt)。主题、篇幅、资料范围和目标分由你决定。想试用可以说“用自带课堂数据做 7 页示例”。[操作指南](docs/操作指南.txt)包含续做和记录偏好的例子。

## 怎样知道规则已生效

新对话无需再次描述排版偏好。V54 让模型读取正式规则，对照科学问题安排证据，检查封面代表图、标题、结论箭头和相邻实页的出场顺序。发现缺项先修复，再交付。可以问“请给我看这版的实页复核记录”。未完成实页复核时只能标为草稿。详见[制稿与验收](.agents/skills/ppt-studio/references/delivery.md)。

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
- V54 保留 V53 的风格配置、评分权重、历史提示和制稿工具。完整 ZIP 放在 [Releases](https://github.com/2hbeta/PPT-skill-for-academia/releases)，历史案例按需检索。个人记录留在自己的项目内。

[制稿 Skill](.agents/skills/ppt-studio/SKILL.md)　·　[制作记忆](.agents/skills/ppt-studio/memory/memory.md)　·　[分阶段提示](.agents/skills/ppt-studio/prompts/prompt-cards.md)　·　[评分依据](.agents/skills/ppt-studio/judge/rubric.md)　·　[全部工具](.agents/skills/ppt-studio/references/usage.md)
