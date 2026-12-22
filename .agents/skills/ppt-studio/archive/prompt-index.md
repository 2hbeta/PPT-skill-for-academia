# 原始提示词检索目录

以下是从当前工作台代码按模块导出的中文长文本、英文任务指令和插值模板。包括部分边界校验和报错，保留函数与原始行号。已去除运行时参数、隐私数据和环境配置。提取器不把任一历史请求当作通用提示词。

选择当前步骤后，用 `python scripts/studio.py prompts 模块名 --find 关键词` 检索压缩词库。这里的命令以技能目录为基准。归档仅作查询，旧的工具名称、JSON 返回要求和工作台运行方式只在原环境有效。日常用 [分阶段提示](../prompts/prompt-cards.md)。

## 任务与上下文

| 模块 | 文本条数 |
|---|---:|
| task_decisions | 17 |
| orchestrator | 10 |
| academic_recipe | 11 |
| memory | 5 |
| conversation | 23 |
| lecture_units | 5 |
| lecture_sections | 15 |
| workbench | 7 |
| workflow | 113 |
| procedural_memory | 31 |
| studio_agent | 15 |
| agent_tools | 21 |
| engine | 30 |
| models | 36 |
| live_controls | 17 |
| app | 154 |
| local_llm | 28 |

## 科学规划

| 模块 | 文本条数 |
|---|---:|
| science_story | 42 |
| science_judge | 4 |
| academic_story | 19 |
| academic_brief | 40 |
| academic_quality | 10 |
| academic_talk | 4 |
| lecture_narrative | 23 |
| topic_lecture | 11 |
| topic_lesson | 45 |
| lecture_design | 16 |

## 证据与原图

| 模块 | 文本条数 |
|---|---:|
| topic_discovery | 21 |
| topic_catalog | 1 |
| topic_evidence | 15 |
| topic_sources | 6 |
| topic_resolution | 1 |
| scholarly_images | 8 |
| scholarly_venues | 1 |
| source_verification | 15 |
| literature_context | 3 |
| evidence_links | 4 |
| review_sources | 6 |
| research | 28 |
| research_pdf_worker | 6 |
| docx_manuscript | 3 |
| figure_editor | 10 |
| topic_crop_check | 16 |
| academic_reference | 7 |
| paper_inspection | 25 |
| institution_art | 48 |
| publication_art | 4 |
| academic_visuals | 30 |
| web_materials | 8 |
| research_pdf | 9 |
| deck_sources | 12 |

## 写稿与版式

| 模块 | 文本条数 |
|---|---:|
| paper_authoring | 201 |
| paper_continuation | 4 |
| academic_sequence | 70 |
| academic_lecture | 47 |
| academic_calibration | 63 |
| academic_policy | 11 |
| academic_arrange | 6 |
| academic_tables | 6 |
| academic_delivery | 10 |
| topic_deck | 42 |
| topic_shapes | 6 |
| diagrams | 22 |
| topic_resume | 31 |
| original_editing | 40 |
| original_pagination | 13 |
| slide_layout | 4 |
| meeting_pages | 6 |
| revision_layout | 6 |
| slide_limits | 4 |

## 评审与返修

| 模块 | 文本条数 |
|---|---:|
| goal_loop | 66 |
| delivery_review | 36 |
| repair_planner | 14 |
| repair_acceptance | 1 |
| iteration_repair | 8 |
| review_lanes | 2 |
| topic_review | 81 |
| topic_repair_tools | 11 |
| paper_repair | 32 |
| paper_revision | 44 |
| experiment_revision | 6 |
| original_guard | 24 |
| preserve | 36 |
| lecture_receipt | 19 |

## 评估与学习

| 模块 | 文本条数 |
|---|---:|
| scoring | 11 |
| score_calibration | 30 |
| score_reflection | 2 |
| style_calibration | 6 |
| academic_reviews | 10 |
| academic_training | 9 |
| revision_learning | 12 |
| revision_feedback | 35 |
| revision_preference | 4 |
| preference_assets | 16 |
| exemplars | 14 |
| collection_review | 18 |
| ppt_reward | 1 |
| ppt_layout_rlhf | 5 |
| library | 25 |
| batch_evaluation | 26 |
