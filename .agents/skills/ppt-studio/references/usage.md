# 独立工具用法

S 是含本技能 SKILL.md 的目录。在可写的项目目录工作，下文把 `python -I -B "<S>/scripts/studio.py"` 简写为 `studio`。把 `<S>` 换为真实路径。macOS 常用 `python3`。没有同名全局命令。Python 3.10 及以上，基础制稿只用标准库，不发网络请求、不读取 API 配置。建议先做一次自检。

科研新稿按 [V54.3.3 制稿与验收](delivery.md) 做整稿复核，指定目标分时参考 [goal 的准备与复评](../judge/goal.md)。

## 可执行的动作

先看[切页决策表和完整实例](sequence-guide.md)。四份高分原稿重建范例为 `inference`、`milestones`、`boundary`、`portfolio`。其余模板名称可选 `defense`、`agenda`、`sample`、`fields`、`decisions`。以下命令由 Codex 在任务目录执行。第二行的 JSON 是可修改的计划，示例插图指向内置素材。新稿须更换对应的 file、sha256、图题、来源、讲述和身份。内置示例不要用作新研究的证据。

```text
studio template defense 成稿/短答辩.pptx
studio template defense 制稿/计划.json
studio build 制稿/计划.json 成稿/复建.pptx
studio cuts 制稿/计划.json 成稿/复建.pptx
```

`cuts` 读取输出文件的完整放映顺序，列出 retain、enter、exit，核对计划中的出场顺序、图源、裁区、位置、图题、公式与备注。按证据含义的人工判断不能交给文件摘要。使用 PowerPoint 手改过的稿件可先 inspect 和 compare，再对照实际投影复核。

### 裁判怎样复核切页

以上最后一条只核对结构，输出 `review=pending`。学术报告还要做[切页合理性复核](../judge/cut-judgment.md)。由 Codex 执行下面步骤，无需用户填写评审单。

```text
studio render 成稿/复建.pptx 复核/第一版
studio cuts 制稿/计划.json 成稿/复建.pptx --renders 复核/第一版 --prepare 复核/待评.json
```

`render` 成功导出逐页 PNG 后写 `render.json`。用新目录，保留旧稿。将评审单、用户原始要求、原图、放映画面和讲稿交给裁判角色，先不展示写手的选型和理由。单会话也可按裁判要求换角度复读，不得声称调用了另一个模型。查看每张 PNG 及上下游，先查原图和来源，再写 `复核/已评.json`。保留原字段，不改任务、页码、备注、文件名与版本标识。

- 在 `context_observation` 说明封面、导航等前置画面是否影响学生作答。每屏 `observation` 写本屏可见证据。每组 `recommended` 填四种讲法之一，`counterfactual` 写合并、分开或删除中间一步的具体影响。
- `readable`、`order_ok`、`science_ok` 依次检查可读性、出场顺序、科学依据。填 JSON 布尔值，未核实用 null。用 `reason` 写依据，`verdict` 选 pass、revise 或 pending。返修和待核必须在 `repair` 写明页码、动作或待补材料。若推荐改为另一讲法，不得判现状通过。
- 校验已填结果。命令成功只表示评审记录可用，必须读取 `review` 结论。revise 触发修订和重审，pending 先补证据。通过后仍要核验整稿。

```text
studio cuts 制稿/计划.json 成稿/复建.pptx --renders 复核/第一版 --review 复核/已评.json
```

计划、成稿或渲染改变后，用新文件名重新导出、复核。评审单与当前版本绑定。无法使用脚本的旧稿或手改稿可用可信渲染器导出后逐屏按同一标准记录。缺实际画面时只汇报已做的结构检查。不要手填渲染凭证。

### 其他工具

| 用途 | 命令 |
|---|---|
| 校验文件并在内存重建示例，检查风格、评分和排序 | `studio check` |
| 检查渲染环境 | `studio doctor` |
| 取适用指令 | `studio brief teaching --request "讲给本科生，讲清研究突破"` |
| 查原始提示片段 | `studio prompts list`，`studio prompts science_story --find 证据 --limit 4` |
| 重建标准样稿 | `studio demo output/demo.pptx` |
| 重建课堂数据示例 | `studio demo output/classroom.pptx --classroom` |
| 导出逐页 Markdown 讲稿与图源 | `studio notes output/demo.pptx output/notes.md` |
| 从自己的计划构建新稿 | `studio build mytalk/plan.json output/talk-v1.pptx` |
| 检查 XML、图、文字和讲稿并另存报告 | `studio inspect output/talk-v1.pptx --report output/check-v1.json` |
| 检查改前改后原生对象与图片差异 | `studio compare earlier.pptx revised.pptx` |
| 导出实页 | `studio render output/talk-v1.pptx output/render-v1` |
| 用已学的布局参数辅助选择 | `studio rank candidates.json` |
| 计算四维总分 | `studio grade 9 8 7 6`，权重可显式传 `--weights 30 30 20 20` |

输出必须是新路径，位于技能目录外。`check` 仅写标准输出。其余报告可能含原文、个人或未公开资料，保存在当前项目。`compare` 先按文件页序排查，增删页后要再按内容配对。`inspect` 不是 OCR，组合对象、公式、表格值、标注、动画、字形和遮挡需看实页。`grade` 按风格、主题匹配、排版、图表的顺序接收 1–10 分，只计算输入的分数，例子结果为 77/100。`rank` 只对同样满足科学和阅读要求的方案使用。示例输入在 [expect.json](../demo/expect.json) 的 layouts 数组，复制数组本身。boxes 是 0–1 相对整页的真实可见图框，依次为左、上、宽、高。先实测再标 safe。模型输出是相对排序值，不是百分制人评。

## 计划格式

以 [plan.json](../demo/plan.json) 为可运行例子。在项目另建一个普通目录放计划与素材。逐项重写，清除原署名、日期、主题、图、哈希、数据、时间和结论。UTF-8 JSON 不带注释。单图和双图排版由脚本提供，其他结构用 custom 或合适的原生编辑工具。

- **整稿**。`title` 必填。`subtitle date place affiliation email presenter` 为独立可选字符串。`authors` 为依原顺序的姓名数组，也可用 `{"name":"姓名","marker":"1*"}`，多人须用 `presenter` 精确匹配唯一姓名。文献讲解可仅填报告人，论文作者放进出处。`font` 可指定本机已有的东亚字体，注意替换后实测。`thanks` 默认“谢谢”。
- **背景和代表图**。`background` 和 `hero` 分别填 figures 的键。前者必须是允许填满裁剪的装饰图，后者等比显示。`shade` 用深色调暗明亮背景，范围 0–100000。内置 `@assets/berry-surface.png` 和 `@assets/ferroelectric-wave.png` 仅适合相关主题。空背景会显示深蓝占位，最终稿优先选择能代表课题的素材。不得把有坐标的实验数据当满幅裁切背景。
- **图片**。`figures` 为唯一键到对象的字典。`file` 填本计划同级或子目录 PNG/JPEG，或上述内置路径。不要给绝对路径或上级路径。`source` 逐图给作者、文章、图号、许可与改动说明，私人数据可用内部样品和文件标识。`caption` 是简短下图题，`alt` 可补充可访问性文字。`decorative:true` 限背景。`sha256` 可核验源图。`crop:[左,上,宽,高]` 与 `masks:[[左,上,宽,高]]` 全都按原图像素，从左上算，遮罩要在裁区内。PPTX 保留完整嵌入图和可移除遮罩。**裁切无法脱敏**。分享前确保全部嵌入内容都允许公开。
- **节奏**。`cover`、`closing` 分别给 `seconds` 正整数和 `notes` 字符串。`sections` 是有序数组，每章有 `title`、可选的 `transition` 备注和非空 `pages`。多章默认 `navigation=separate`，总览之后每章分别高亮约一秒。单章默认 combined，明确选择 combined 时第一个目录页同时高亮第一章。none 只在确实不需要目录时用，多章须写 `navigation_reason`。总览默认 10 秒可用 `overview_seconds` 修改。只有用户严格限定总数时才设置顶层 `exact_pages`。顶层 `seconds` 可省略，若给出必须等于全稿含转场时长之和。时间记录在讲者备注里，不强制自动翻页。
- **正文**。每页给 `title`、`notes`、正整数 `seconds`、`figures` 键数组与 `points` 结论数组。要点可为字符串或 `{"text":"…","bold":true,"arrow":true,"size":21}`。`source` 补充事实来源，无图页必填。`summary` 单独给标题、要点、来源、秒数和备注，自动在致谢前插入。不要再手工加入目录、封面或致谢页。
- **正文版式**。`layout` 可选 text 无图、single 左图右文、wide 宽图、pair 双图。stage 放一幅左图，下一页必须是同标题且第一幅图相同的 pair。`hold` 可列必须与上一页位置、内容和裁区相同的图键。用图例时至少核对左右图题和单位。不能通过时先找遗漏或裁区问题，不要为过检查硬删数据。
- **自定义画面**。`layout:"custom"` 仍有页眉页码，`elements` 按叠放顺序列出全部内容，`points` 不自动显示。frame 为 960 × 540 磅画布下的左、上、宽、高，正文通常留在 y=90–500。`{"kind":"figure","key":"id","frame":[42,100,410,276]}` 需与 figures 数组顺序一致，另放图题。`{"kind":"text","text":"结论","bold":true,"arrow":true,"align":"left","size":21,"color":"000000","frame":[500,180,410,85]}`。`{"kind":"shape","type":"rightArrow","fill":"276CCA","frame":[450,202,34,18]}`。允许 rect、roundRect、ellipse、四方向箭头、triangle 和 diamond。需要复杂图表或原生公式时用可用的等价编辑工具保留可编辑性。

## 直接用数据做题图

见 [课堂计划](../lab/plan.json) 和 [示例实页](../lab/preview.png)。模拟数据与用法说明在 [数据说明](../lab/SOURCES.md)。表格驱动的数据题图可替代装饰性图片背景。上方保留输入量，下方保留响应的原始读数，以真实坐标分布保持比例。图形、连线与标签都是原生对象。`data_cover` 与 `background` 二选一。`hero` 仍可使用未变形的代表图。

```json
{
  "data_cover": {
    "file": "input.csv",
    "x": "Power_mW", "y": "A_mV",
    "x_unit": "mW", "y_unit": "mV",
    "caption": "探测器 A 的响应示意（25 °C）",
    "source": "本次课堂模拟数据"
  }
}
```

选择本项目内有标题行的 UTF-8 CSV。可用 `sha256` 锁定原始文件。只适合点数少、横轴严格递增、数值完整且可读的序列，保留输入精度，单位由撰稿者核对。非单值、磁滞回线、密集谱图、缺测或有误差棒时应选完整的原图呈现。不要移除不符合预期的点。题图只为帮助理解，不能替代正文证据。修改 CSV 后请重新核图、核文、核算，不能只更新封面。

## 核对交付物

制稿前用 `studio preflight 计划.json`。交付 PDF、单稿网页或双稿对照时，按[核验与返修命令](delivery.md#交付文件核对)使用 `studio delivery`。

## 实际渲染

先用 `studio doctor` 探测。按[环境与备选方案](compatibility.md)选择字体和预览方式。自动模式依次尝试 Windows 桌面 PowerPoint、已安装的 LibreOffice，逐页转图可用 pdftoppm、pdftocairo 或 pypdfium2 + Pillow。手动导出的可信 PDF 可用 `studio preview-pdf 稿件.pdf 新目录 --pages 7` 辅助核对，把 7 换为实际页数。没有自动渲染时，内部新稿可先看 reading.html。该文字稿和手动转图都不能代替实页凭证。请遵守本机策略，不要关闭安全保护。

检查 `text_to_verify` 及逐页实图，尤其是多作者下划线、主标题、坐标、图题、图边、备注指代与残缺文字。无可用渲染工具时，保留可编辑文件并注明只做了结构检查。原工作台工具名在 [能力表](../memory/tool-map.json)，当前接收方可以用本会话可用的阅读、联网检索、图像查看或渲染功能完成对应步骤。本包不安装 MCP、模型、浏览器和办公软件。
