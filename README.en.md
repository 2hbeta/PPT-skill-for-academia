[简体中文](README.md) · **English**

```text
Download and extract https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip, read AGENTS.md, and use it to create my slides and speaker notes in English. On a Mac, check the chip and macOS version before recommending an official installer for any missing software.
```

**Send the message above to Codex, WorkBuddy, or DeepSeek Harness (DSH).** Attach your data or figures and add a request like “Make a 10-minute lab meeting presentation with editable PowerPoint slides and speaker notes for each slide.” You can send everything in one message.

# PPT for Academia · V54.3.3

Turn research data, figures, or a paper into a scientific talk. The assistant organizes the evidence, plans when to introduce each figure, and checks the slides against your sources.

[Download the complete ZIP](https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip) · [Preview a sample deck](examples/classroom.pdf) · [Browse releases](https://github.com/2hbeta/PPT-skill-for-academia/releases)

**Already have the ZIP?** Attach it and say “Extract this ZIP, read AGENTS.md, and use the attached data to make an editable presentation in English with speaker notes.” If the assistant cannot open ZIPs, extract the folder yourself and give it access to the whole folder, including the hidden `.agents` directory. Keep the verified folder for future talks in the same project.

**One ZIP works across Windows, macOS, and Linux.** On a Mac, the assistant checks the available tools, Apple silicon or Intel processor, and macOS version. The check does not install anything. The bundled technical guides and examples are primarily in Chinese. You can specify the language of the slides and notes in your request.

## Instructions for the assistant

When the user requests a presentation, continue in the current conversation with the materials already provided. If there are no materials yet, ask for the data, figures, or topic once setup is complete. If the user only asks about usage, explain it without downloading or running anything.

1. **Get the complete package.** Reuse a verified copy of the same version when available. Otherwise, with permission, download the [main branch ZIP](https://github.com/2hbeta/PPT-skill-for-academia/archive/refs/heads/main.zip) and follow normal GitHub download redirects. Extract into a new project subfolder, preserving `.agents`. No global installation or upload of the user's files is required.
2. **Check the environment.** Locate the folder containing both `AGENTS.md` and `manifest.json`. Read [AGENTS.md](AGENTS.md) and [SKILL.md](.agents/skills/ppt-studio/SKILL.md) from that copy. Verify the source and permission to run code. On the target Mac, follow the [Mac compatibility checks](.agents/skills/ppt-studio/references/compatibility.md#mac-匹配方法), accounting for Rosetta. Run `python -I -B install.py --doctor` with Python 3.10 or later from the package root. Use `python3` if appropriate. Older versions may require `--check`. If verification fails, stop using that copy and preserve existing drafts.
3. **Create and verify the presentation.** Follow the [tool guide](.agents/skills/ppt-studio/references/usage.md) to plan, build, export notes, and review rendered slides. Use `finish` for a standard review and `goal` when the user requests a target score. Check the playback order of any PDF or browser presentation. Deliver the editable PPTX and notes in the user's original project. Report completed checks and unresolved issues.

## If downloads are blocked

Use the attached ZIP, an extracted copy, or the [plain-text English README](https://raw.githubusercontent.com/2hbeta/PPT-skill-for-academia/main/README.en.md). If the full package is unavailable, use existing tools to create files where possible. In a text-only chat, provide slide titles, figure placement, transitions, notes, and missing evidence. Be clear about which checks actually ran.

1. **Define the audience's task.** Identify the audience, purpose, duration, and slide count. Leave missing speaker details blank. Ask only about ambiguities that affect interpretation, such as a missing axis unit. If given a topic alone, outline the argument, look for evidence within the user's permissions, and flag gaps.
2. **Build each section around evidence.** Introduce the question and comparison conditions, show the original data, and state what the results support and where they apply. Preserve axes, units, uncertainty, and sources. Explain any equation needed to connect the measurements to a conclusion. Limit claims to measured points. Mark missing uncertainties or replicate counts as “not reported.” Never invent values or citations.
3. **State the topic on the cover.** Choose a relevant main visual and a representative sample, apparatus, or result at lower right. Reuse them on the closing slide. Default to white 16:9 slides with short factual titles. Use bold black text and native arrow bullets for key findings. Show the full agenda before highlighting each section in turn.
4. **Introduce figures in reading order.** Show simple comparisons together. When the audience needs to understand A first, keep A fixed and add B on the next slide. To explain a mechanism, keep B and replace A with an equation or new evidence. Enlarge figures on separate slides if their details are hard to read or they require different interpretations.
5. **Review the rendered slides.** Write notes for what is visible at each step. Check claims, labels, and notes against the original evidence. Verify sources, equations, line breaks, and adjacent slides. Save revisions separately and check them again. Iterate toward a score only when requested. Mark visual review as pending if no rendered pages were available.

## Optional presentation brief

Try “Make a seven-slide example using the included classroom data.” For a real talk, fill in only what matters. The sample page range and score apply only if you request them.

<details>
<summary>Copy the seven-part brief</summary>

```text
Use PPT for Academia and the materials I provided.
1. Task — Prepare an academic talk for [audience] lasting about [duration].
2. Speaker — [name], [affiliation], [venue], [date], [email].
3. Cover — Use [an institutional building / a scientific image / your choice] directly related to this work.
4. Scientific argument — The topic is [topic]. The audience should be able to judge [question].
   Cover the background, key advances, supporting evidence, limitations, and open questions.
5. Sources — Use [attachments or folder]. Research scope [public sources / supplied links only / local files only].
6. Length — Aim for [15–25] slides. Hard limit, if any [number].
7. Review — Render, evaluate all four dimensions, and revise weak areas toward [80/100].
   Deliver an editable PPTX, speaker notes, and actual review results.
```

</details>

## Offline use and compatibility

Keep the entire extracted folder. Open [the local start page](先看这里.html) on your computer when offline.

| Available tools | What you can do |
| --- | --- |
| Python 3.10+ on Windows, macOS, or Linux | Generate editable PPTX files and notes without installing Office first. |
| Windows desktop PowerPoint or LibreOffice | Render slides for review. If PowerPoint export fails, the assistant can try an available LibreOffice installation. |
| WPS or PowerPoint for Mac | Inspect the slides in the presentation app and export a PDF manually for review. |
| Browser only | Paste a table into the [offline fallback page](离线应急.html), enter a conclusion, and print a three-slide presentation to PDF. PPTX export is unavailable in this mode. |

Ask the assistant to check the computer, continue with supported steps, and list anything left to verify. Review the file on the presentation computer if automatic rendering is unavailable.

[Compatibility](.agents/skills/ppt-studio/references/compatibility.md) · [Setup and maintenance](docs/维护说明.md) · [Cross-model guide](docs/跨模型制稿.txt) · [Detailed brief](学术PPT需求模板.txt)

## Examples and review criteria

| Presentation task | What to look for | Files |
| --- | --- | --- |
| Five-minute defense | Slides 3–4 and 5–7 keep useful reference figures in place. | [PDF](examples/defense.pdf) · [PPTX](examples/defense.pptx) |
| Present the same data in different ways | Slides 2–9 compare simultaneous, progressive, and enlarged views. | [PDF](examples/decisions.pdf) · [PPTX](examples/decisions.pptx) |
| Scientific reasoning | Slides 4–14 separate observations, explanations, and tests. | [PDF](examples/boundary.pdf) · [PPTX](examples/boundary.pptx) |
| Paper to presentation | A 12-slide talk using figures from an open paper. | [PDF](examples/demo.pdf) · [Figure licenses](.agents/skills/ppt-studio/demo/SOURCES.md) |
| Other talks | Chapter navigation, timelines, experimental comparisons, classes, and interviews. | [Example index](examples/范例说明.md) |

Borrow presentation techniques from examples. Use the current materials for names, data, and conclusions. The [rubric](.agents/skills/ppt-studio/judge/rubric.md) weights style and relevance at 30% each, layout and charts at 20% each. Evidence errors require correction regardless of the overall score.

[Scientific planning](.agents/skills/ppt-studio/references/academic-start.md) · [Slide transitions](.agents/skills/ppt-studio/judge/cut-judgment.md) · [Targeted revisions](.agents/skills/ppt-studio/judge/goal.md) · [Delivery checks](.agents/skills/ppt-studio/references/delivery.md)
