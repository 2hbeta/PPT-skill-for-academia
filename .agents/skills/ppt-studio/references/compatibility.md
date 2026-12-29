# 换电脑时怎样继续制稿

## 先检查，再选能完成的步骤

在用户的工作目录运行。下文的 `studio` 是 `python -I -B "<S>/scripts/studio.py"` 的简写，S 代表本技能的实际目录。第一次使用时先检查当前环境已有的解释器，Windows 也试 `py -3`，macOS、Linux 也试 `python3`，确认版本至少为 3.10。保留路径引号。整包在根目录运行一次 `python -I -B install.py --doctor`，独立安装则依次运行 `studio check` 和 `studio doctor`。检查不启动 Office，不会改动用户的系统或下载依赖。

| 检查结果 | 助手应做的事 | 交付边界 |
| --- | --- | --- |
| 标准库可用 | 沿用本次科学计划，运行 build、inspect、notes | 可编辑 PPTX 和逐页讲稿。还需检查实页 |
| 有 Windows 桌面 PowerPoint 与 PowerShell | 直接用 `studio render 稿件.pptx 预览`，保留系统的脚本策略 | 成功时取得 PNG、文字范围和可能的 PDF |
| PowerPoint 不可用或导出失败 | 自动尝试已安装的 LibreOffice，使用独立临时配置。兼容渲染后重点检查中文、公式和行距 | 有 PDF 转图工具时可导出逐页图。失败的上一轮图片不会混入 |
| 有 PDF，转图工具不可用 | 留下 PDF，说明缺口。可换机后重跑或在可信软件中阅读 | 不产生实页凭证，不能自动验收 |
| 只有 WPS、Mac 版 PowerPoint 或其他本机软件 | 用可用软件打开自制稿，核对字体和布局。在已授权的情况下另存 PDF，用下方手动命令辅助看图 | 不依赖 AppleScript、宏或降低系统安全设置。手动导出须另核与原稿的一致性 |
| 无自动渲染器 | 对本包新稿，自动模式提供 `reading.html`，另用 `studio notes 稿件.pptx 讲稿.md` 提取讲稿 | 文字草稿不还原图、公式、动画与版面，不含备注。第三方文件不自动另存文字 |
| 没有合适的 Python | 先读规则，已有等价文件工具时继续制作。没有制稿工具则整理每页讲述任务、图表和讲稿 | 可用浏览器应急页做简单数据汇报，不能声称完成 PPTX 制作或验收 |

整包的应急页为根目录的《离线应急.html》，独立安装后在 S 下的 `templates/offline.html`。读取本机 CSV 或 TSV，第一列为数值横轴，其余 1–4 列为同单位纵轴，至多 500 行。主题、实验条件与结论由使用者填写。支持三页放映和浏览器打印为 PDF。浏览器不会向模型发送数据。

## Mac 匹配方法

由助手检查，用户无需手动选安装包。技能的 ZIP 和 Python 源码通用。下载软件和安装软件是两件事，只有在用户授权范围内才操作。

1. **确认在哪台电脑运行。** 先找已有的可用 Python 3.10+。在目标 Mac 上，有合适 Python 就运行整包的 `python3 -I -B install.py --doctor` 或独立技能的 `studio doctor`，查看 `macos`。没有合适 Python 时，在包根目录执行 `/bin/sh .agents/skills/ppt-studio/scripts/mac-check.sh`，独立安装时执行 `/bin/sh "<S>/scripts/mac-check.sh"`。脚本只读取系统信息，无需安装工具或改变文件权限。
2. **识别真实芯片。** 用系统版本、处理器架构和 [Rosetta 翻译状态](https://developer.apple.com/documentation/apple-silicon/about-the-rosetta-translation-environment)交叉核对。Apple 芯片上的转译进程可能报告 x86_64，应按 arm64 选择。如果助手实际运行在远程容器或无法确定芯片，别推断用户电脑型号。仅在确实需要选包时，按苹果的[关于本机说明](https://support.apple.com/zh-cn/116943)确认「芯片」或「处理器」及 macOS 版本。
3. **只补缺少的工具。** 现有 Python 能用就继续生成 PPTX 和讲稿。没有 Python 且没有其他制稿工具时，查 [Python 官方 macOS 下载页](https://www.python.org/downloads/macos/)，找版本 ≥ 3.10 且兼容本机的稳定版 [universal2 安装包](https://docs.python.org/3/using/mac.html)。优先使用同时支持 Intel 和 Apple 芯片的 macOS .pkg，不选 Windows 安装器、源码包或预发布版。
4. **预览软件可选。** 有演示软件时可手动导出 PDF。只有需要自动预览又缺少可用渲染器时，才从 [LibreOffice 官方下载页](https://www.libreoffice.org/download/) 选 macOS 主程序。Apple 芯片选 Apple Silicon（arm64 / aarch64），Intel 选 Intel（x86_64）。语言包不能替代主程序。
5. **核对具体版本后再给用户结果。** 将目标 macOS 版本与所选发行版当时的官方最低要求逐项比较，LibreOffice 另查[系统要求](https://www.libreoffice.org/system-requirements/)。只推荐兼容的具体版本，附官方链接、适用架构和用途。版本要求会变，检测结果只用于筛选。不能确认兼容性时不猜下载地址，改用已有工具或手动复核。若获准安装，安装后重新探测并用一份示例验证。

## 预览结果怎么判断

- `doctor` 返回候选工具，`render` 才尝试实际导出。优先用自动模式。只在指定引擎复测时加 `--backend powerpoint` 或 `--backend libreoffice`，失败时不切换。LibreOffice 装在特殊位置时可让当前进程读取 `PPT_STUDIO_SOFFICE`，值为受信任的 soffice 可执行文件绝对路径，不带其他参数。
- 转图依次尝试已有的 pdftoppm、pdftocairo、pypdfium2 + Pillow。纯标准库制稿不需要它们。Python 备选在当前解释器的隔离模式中探测，用户级包未必可见。不要加 `-S` 禁用本来可用的库。
- `render` 返回 `status=rendered` 只表示已生成并绑定完整实页。查看 `failures`、`text_to_verify`、`pdf_proof` 和每页实图。没有可用实页时 `pending`、页数不符时 `revise` 均以非零退出。失败后读返回信息，保留已有文件，再次执行用新目录。无凭证不运行正式验收。仍按[验收说明](delivery.md)检查要求、原图与相邻页，报告实际完成程度。
- 手动导出的可信 PDF 可用 `studio preview-pdf "手动导出.pdf" "人工核对" --pages 7` 转为看图用的 PNG，7 替换为原稿页数。页数相符也只供人工核对，不生成 `render.json`。不可复制旧凭证或更名冒充本次实页。
- 处理第三方稿件先做来源与静态检查。沿用 `render --external` 的限制，禁用自动预览的文件不可经备选工具绕过限制。

## 换机时的字体

新稿默认 `--font-profile auto`，按本机识别的中英文字体选取，箭头采用 Unicode 原生项目符号。已知放映环境时，`build`、`template` 或 `repair-claims` 也可指定以下方案。外部改稿只处理指定的结论段落，不替换整稿字体。

| 方案 | 拉丁文字 / 中文 | 用途 |
| --- | --- | --- |
| portable | Noto Sans / Noto Sans CJK SC | 放映端也装有这两套字体 |
| mac | Helvetica Neue / PingFang SC | 已确认目标 Mac 有对应字体 |
| office | Aptos / Microsoft YaHei | 复现旧版，箭头另需 Wingdings |

不嵌入或下载字体。检测结果是本机线索，不能保证另一台电脑装有相同字体。无图形环境或没有字体枚举工具时，识别可能不全。遇到缺字、箭头变形、折行或图注遮挡，换用已确认的字体重新生成并看实页。跨机放映可同时携带已核对的 PDF 和原稿。自检与预制示例始终沿用固定基线。

如果路径过长或没有写入权限，请选可写的短目录，保留整个包和计划引用的相对路径。不要只复制可见文件，不写入技能目录。更换电脑后重新检查环境，不复用另一台电脑的检测结果。
