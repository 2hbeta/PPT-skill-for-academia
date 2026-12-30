**简体中文** · [English](README.en.md)

```text
请下载并解压 https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip ，读包内的 AGENTS.md，按里面的规则帮我做 PPT。如果是 Mac，请先识别芯片和系统版本，按需匹配官方安装包。
```

**把上面这句话发给 Codex、WorkBuddy 或 DeepSeek Harness（DSH）。** 接着发数据或图片，说一句「用这些资料做 10 分钟组会汇报，给我可编辑的 PPT 和逐页讲稿」。也可以一次发完。

# PPT for Academia · V54.3.3

助手有联网和文件操作权限时，会自行下载、解压并读取规则。同一项目下次直接发资料即可。

**Mac 和其他电脑用同一份 ZIP。** 助手会先查看现有工具。如果确实缺软件，再按 Apple 芯片或 Intel、macOS 版本筛选官方安装包。检测不会安装软件。详见 [Mac 匹配方法](.agents/skills/ppt-studio/references/compatibility.md#mac-匹配方法)。

## 给助手的操作说明

用户要求使用本项目制稿时，请在当前对话内完成准备工作。有材料就接着做，没材料时准备好后只需说「可以发数据、图片或主题了」。只问用法时不下载或执行程序。

1. **取完整包。** 优先复用本项目中已验证的同版完整包。首次使用时，按用户授权下载 [GitHub 官方 ZIP](https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip)，允许 GitHub 官方下载域名的正常重定向。解压到新的工作子目录，保留隐藏目录 `.agents`。无需切换项目、全局安装或上传用户材料。
2. **读同版规则。** 找到同时包含 `AGENTS.md` 和 `manifest.json` 的根目录。先读 [AGENTS.md](AGENTS.md) 和 [.agents/skills/ppt-studio/SKILL.md](.agents/skills/ppt-studio/SKILL.md)。确认来源和执行权限后，Mac 先按[芯片与系统版本](.agents/skills/ppt-studio/references/compatibility.md#mac-匹配方法)检查环境。用已有 Python 3.10+ 在包根目录运行 `python -I -B install.py --doctor`。旧版没有该选项时用 `--check`。校验失败就停用该副本，不要覆盖已有稿件。
3. **直接制稿。** 沿用本次需求和附件，按[工具说明](.agents/skills/ppt-studio/references/usage.md)制定计划、制稿、导出备注并核对实际页面。普通新稿用 `finish`，指定目标分用 `goal`。交付 PDF 或放映网页时核对顺序。将可编辑 PPTX 和逐页讲稿交到用户原项目，标明检查结果和待核项。

## 下载受限时的备选方案

助手无法下载时，可把[完整 ZIP](https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip)作为附件交给它。已经解压过就直接读包内 `AGENTS.md`。只有文本访问能力时，可用[纯文本 README](https://raw.githubusercontent.com/2hbeta/PPT-skill-for-academia/main/README.md) 或以下规则继续。

拿不到完整包时，能生成文件的助手可以用现有工具制稿。只能对话时，给出逐页标题、图表安排、切页方式、讲稿及待补证据。没有运行完整包就不要声称通过其验收。

1. **先想听众要得出什么判断。** 从需求里提取听众、时长、用途和页数。缺署名、单位等信息就留空。只追问会影响判断的关键歧义，例如纵轴的单位。只有主题时先拟主线，按用户授权找证据，资料不足处标待补。
2. **从数据组织报告。** 每一节先交代问题和比较条件，再展示原图或数据，最后说清结论及其适用范围。保留坐标、单位、误差和来源。若要从测量推到结论，给出必要的公式和变量含义。只对实测点下结论，别把离散点说成整个区间。未提供误差或重复次数时写「未提供」，不能推断没有误差或仅测了一次。不编造数值或引用。
3. **封面直报题。** 用与本次工作直接相关的主视觉，右下放有代表性的样品、装置或结果图，末页呼应。正文默认 16∶9 白底，短标题直陈结果。主要结论用黑色粗体和原生箭头项目符号。多章先给完整目录，进入各章时高亮当前位置。
4. **按读图任务切页。** 一眼能比较的两图同屏。要先看 A 再对照 B，就保持 A 的位置，下一页加 B。需要解释机制时，保留 B，把 A 换成公式或另一项证据。读法不同或细节太小就各讲一页。比如两条曲线共用横轴，可先讲对照组，再在原坐标上加入实验组。
5. **交付前看实际页面。** 逐页写讲者备注，讲稿只解释当屏可见内容。逐个用原始数据核对标题、图中标注和讲稿，再检查来源、公式、换行和相邻画面。发现问题另存修订，再核对新稿。用户要求目标分时才按目标迭代。没有看到实页就标明待核，不给视觉通过结论。

## 可选资料

想试一试，可以说「用自带的课堂数据做一份 7 页示例」。[先看成品](examples/classroom.pdf) · [详细需求模板](学术PPT需求模板.txt) · [跨模型用法](docs/跨模型制稿.txt)

<details>
<summary>有具体要求时，展开复制七项模板</summary>

选填即可。示例页数和目标分只在你明确选择时生效。

```text
请按 PPT for Academia 的 README 和本次资料制作。
1. 任务　做一份学术 PPT，给【听众】讲，约【时长】。
2. 信息　主讲人【　】，单位【　】，地点【　】，日期【可选】，邮箱【可选】。
3. 首页背景　【单位建筑渲染图／主题相关科学图／自行择优】。主视觉要吸引人，和本次工作直接相关。
4. 科学逻辑　主题【　】，希望听众能判断【　】。
   4.1 【起点、理论与实验发展、关键突破】
   4.2 【现有证据的适用条件与局限】
   4.3 【尚待解决的挑战、机会和可验证的下一步】
5. 资料　【本地附件或文件夹】，网络【可检索公开资料／仅限所附链接／仅限本地】。
6. 页数　【15–25】页，按预计篇幅安排。若有硬性上限请注明。
7. 验收　请按四维标准渲染、复核并返修，目标【80】分（百分制）。未达标就针对失分项修改。交付可编辑 PPTX、讲者备注和实际复核结果。
```

</details>

<details>
<summary>网络受限、需要离线使用或换电脑放映</summary>

需要离线使用时，保留整个解压目录。也可以在本地双击[先看这里.html](先看这里.html)。

| 现有条件 | 可以怎么用 |
| --- | --- |
| Windows、macOS 或 Linux，助手能运行 Python 3.10+ | 生成可编辑 PPTX 和逐页讲稿。无需先安装 Office |
| 有 Windows 桌面 PowerPoint，或装有 LibreOffice | 尝试逐页预览。PowerPoint 自动导出失败时会再试可用的 LibreOffice |
| 电脑上只有 WPS 或 Mac 版 PowerPoint 等演示软件 | 打开稿件检查实页。可手动导出 PDF 辅助逐页看图 |
| 只有浏览器 | 在离线应急页粘贴表格，手填结论，生成三页演示，可打印 PDF。此方式不导出 PPTX |

可直接请助手“先检查电脑，能自动完成的步骤就继续，缺少的检查请标出来”。无自动预览时，仍可把草稿带到放映电脑上核对。详见[不同电脑上的制稿方法](.agents/skills/ppt-studio/references/compatibility.md)。

[操作指南](docs/操作指南.txt) · [环境检测与安装](docs/维护说明.md) · [离线应急页](离线应急.html)

</details>

<details>
<summary>按讲述目的看完整范例</summary>

## 先看哪份范例

| 讲述目的 | 适合观察的页面 | 文件 |
|---|---|---|
| 五分钟答辩 | 第 3–4、5–7 页，连续保留有用的参照图 | [PDF](examples/defense.pdf) · [PPTX](examples/defense.pptx) |
| 同一数据换讲法 | 第 2–9 页，同屏、分步、连续解释、单独放大 | [PDF](examples/decisions.pdf) · [PPTX](examples/decisions.pptx) |
| 科学推理 | 第 4–14 页，分开观察、解释和验证 | [PDF](examples/boundary.pdf) · [PPTX](examples/boundary.pptx) |
| 从论文到讲演 | 12 页报告，含真实开放论文原图和图源 | [PDF](examples/demo.pdf) · [原图许可](.agents/skills/ppt-studio/demo/SOURCES.md) |
| 其他用途 | 多章导航、发展历程、实验对照、课堂和面试 | [全部范例与页码](examples/范例说明.md) |

新稿只借鉴适用的讲法。署名、数据和结论来自本次材料。按[科学主线](.agents/skills/ppt-studio/references/academic-start.md)先确定要回答的问题，再核实证据。封面、科学论证和[切页效果](.agents/skills/ppt-studio/judge/cut-judgment.md)分别复核。提出目标分后才启动[逐轮返修](.agents/skills/ppt-studio/judge/goal.md)，高分不能抵消证据错误。

</details>

[完整技能](.agents/skills/ppt-studio/SKILL.md) · [讲演偏好](.agents/skills/ppt-studio/memory/memory.md) · [评分依据](.agents/skills/ppt-studio/judge/rubric.md) · [验收说明](.agents/skills/ppt-studio/references/delivery.md) · [历史版本](https://github.com/2hbeta/PPT-skill-for-academia/releases)
