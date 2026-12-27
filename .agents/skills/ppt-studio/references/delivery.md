# V54 学术新稿的制稿与验收

在当前项目目录运行。下文 `studio` 代表 `python -I -B .agents/skills/ppt-studio/scripts/studio.py`，独立安装时替换为实际路径。命令由制稿模型执行。先确认当前用户指定的范围和例外。只检查、只打分或只改局部时不扩大范围。

## 写入计划

1. 执行 `studio brief academic --request "本次关键要求"` 和 `studio match academic`。教学、短答辩、组会分别用 teaching、defense、group。在科学计划中记录加载的模式、风格版本、约束、听众任务和依据。计划 JSON 的 `purpose` 用同一模式。V54 包的正式学术配置为 v48，普通学术任务 17 条，科研教学再加 2 条。读适用范例的画面和相邻页。先读原件、图注和坐标，再写逐组方案。范例的身份和数据不能移入新稿。
2. 上部主视觉用本次单位或主题相关的背景，也可用本次数据制作 data_cover。另选一张能认出具体对象的装置、样品、结构或代表结果作为 `hero`，在首尾的右下区域出现。标注图源。若只在 `figures` 中将一幅非装饰图标成 `"representative":true`，修订时可恢复它。缺少合适的对象图时回查原件和许可范围内的图源，不自动拿第一张图充数。
3. 短主题或客观判断用作标题。比如“信号为何反号”可改为“信号的符号反转”。问句留给读图引导的备注。程序按疑问词和估计宽度筛查，裁判仍需检查含蓄设问和啰嗦标题。不要截断化学式。正文确需保留长专名时在该页用 `title_reason` 注明理由，交给实页裁判复核。可在同一对象给出 `short_title` 作为语义已核实的短标题。
4. 正文的第一条、加粗要点及总结各条默认是主要结论。明确的多条结论标 `{"text":"…","role":"claim","bold":true,"arrow":true}`。次要说明用 `role=detail`。自定版式的结论文本元素也标 claim。黑色粗体，原生箭头用 Wingdings 的 Ø，投影上应看到箭头，不能看到 Ø 或方框。标题、图题、来源不用箭头。纯说明页可用 `no_claim_reason` 说明为何没有结论，不能据此跳过实际结论。
5. 按[四种切页判断](../judge/cut-judgment.md)先定听众如何读图。相关图组即使直接并排也写 `layout=sequence`、`decision`、`why`、`steps`，参考 `sequences/decisions.json`。同一简单判断同屏。两项相关重点先 A 后 A+B。物理对应难懂用 A、A+B、C+B，可用公式替换 A。读法独立或图密时分开放大。独立单图可直接 single。避免用目录替代证据切页。检查真实上一页是否已泄露后续答案。

## 从草稿到交付

使用新路径，保留原始计划与稿件。先运行 `studio build 计划.json 初稿.pptx`。核对输出 preferences 和 defects。文件已保存时，返回码 0 也可能代表草稿有待改项。

- 有问题立即返修。`studio repair 计划.json 修订.json` 在同目录另存，恢复已明确的箭头、代表图和短标题。读 remaining。模型自己选图、改写含义、重做切页判断和逐屏讲稿。不得简单删问号、用示例图填空或只改评审分。保留无关页。重新 build，核对实际改动。
- 无机器缺陷后用下面的步骤。评审前要看到本次导出文件的每页画面、原始图、讲者备注和相邻关系。检查遮挡、未清理的子图字母、字体替代与标题。任一实际缺陷仍需返回修订。旧表单与新计划、新文件或新渲染不通用。

```text
studio render 初稿.pptx 实页
studio finish 计划.json 初稿.pptx --brief 任务.md --renders 实页 --prepare 待核.json
studio finish 计划.json 初稿.pptx --brief 任务.md --renders 实页 --review 已核.json
studio notes 初稿.pptx 讲者备注.md
```

`任务.md` 是事前的原始需求与科学计划。将待核表另存，按[评审单](../judge/goal.md)填 cuts、checks 和 pages，包括四维评分与可见证据。subject 的 pages 包括首尾，写明图中对象。titles 和 arrows 的 pages 均列出所有正文与总结页，逐页核对短标题和箭头是否真实显示。先根据任务独立判断切页，再核对当前方案。目标分已指定时两条 finish 改为 goal，复评命令加 `--target 用户分数`。无目标分不自动设分数线。

仅 review=pass 代表这份已填评审记录通过。revise 时模型执行修改、重建、重渲染和复查。pending 时先补证据。禁止用检查脚本冒充看图或以生成成功代替通过。若用户明确要求与默认偏好不同，遵照本次要求并逐项说明例外。工具不适用时给出等价的逐页记录、实际限制及待核项，不能声称脚本通过。不要将测试、自评或私人文件写入公开包。
