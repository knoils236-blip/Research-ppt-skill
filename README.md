# Research-ppt-skill

一个用于生成**中文科研汇报 PPT**的 Agent Skill（`research-report-ppt`），附带本地 PPT 工作台。
输出 16:9 的 `.pptx`，适用于组会文献汇报、课题汇报、开题答辩、项目答辩、进展汇报、毕业答辩和主题综述。可选三种视觉风格。

- **A 藏青学术风**适合组会、文献和课题汇报。
- **B 蓝色答辩风**适合开题、项目和毕业答辩。
- **C 图文答辩风**适合多图比较、研究路线和成果展示。

设计每页时，先确定听众要看出的差别，再按原图比例、读数要求和证据关系安排图文。可以参考截图、视频成稿或已有 PPT 的设计，也可以沿用指定母版。详见[图文设计与放映检查](research-report-ppt/references/reading-layouts.md)。

## 两种使用模式

| 模式 | 输入 | Skill 会做什么 |
|---|---|---|
| 资料模式 | 论文 PDF、研究报告或一组研究材料 | 精读全文、检索背景、把内容分为核心/创新/支撑/次要，理出线索后逐页制作 |
| 主题模式 | 只有一个汇报主题 | 先联网检索综述、代表性论文、研究报告和会议成果，建立 8–15 篇的资料库并分类归纳，把资料清单和大纲给用户确认后再制作；每页标注出处并附参考文献页 |

## 工作流程

1. 明确汇报性质、听众和页数。
2. 精读资料，或联网检索主题资料。
3. **输出 PPT 大纲（`PPT大纲.md`），提醒用户审阅；按意见修改，直到用户确认。**
4. 用户选择制作方式：
   - **直接生成** `.pptx`；
   - **在 PPT 工作台里细调**（见下文）。
5. 交付后询问是否需要演讲稿。需要时输出简练的 Markdown 演讲稿 `演讲稿.md`，每页写本页重点和 30–60 秒的讲法。

## PPT 工作台（`research-report-ppt/workbench/`）

一个随 skill 一起安装的本地网页编辑器。agent 先写出 `deck.json`，再运行

```bash
python research-report-ppt/workbench/serve.py 输出目录/deck.json --no-browser
```

然后用 agent 自带的浏览器打开终端打印的地址。

- 像 PowerPoint 一样编辑：
  - 字体、字号、加粗、倾斜、下划线、字色、高亮、对齐；
  - 插入文本框、形状和图片，可以拖动、缩放。
- 在“编辑 → 模块排列”中选择“按图文内容排布”。工作台会根据图表、公式和说明试排，体检会提示图片过小、图位留白过多和重复说明。
- 点击“公式”输入 LaTeX，离线预览。默认优先导出可编辑的 Office 数学公式，部分多行对齐公式或原生转换不可用时保留高清图片。详见[公式指南](research-report-ppt/references/equations.md)。
- 每页可以切换**不同的内容表达方式**：图表主导、编号要点、对照表格、数据卡片、单图聚焦等，也可以让 AI 再设计。
- 点选元素写批注，交给 AI 修改：
  - 工作台的**所有改动都实时写进 `deck.json`**，待办汇总在 `feedback.md`，AI 读取后就能处理；
  - AI 改完后，工作台自动刷新并可对比前后。
- 还有规则体检、故事线、演示、导出 `.pptx`、导出讲稿 `.md`。
- 只需要 Python 标准库，可以离线使用。

数据格式和 AI 协作约定见 [SCHEMA.md](research-report-ppt/workbench/SCHEMA.md)。将[图文示例](research-report-ppt/references/dense.json)或[公式示例](research-report-ppt/references/equations.json)复制到输出目录并命名为 `deck.json`，即可用上面的命令打开。

## 主要规则（详见 `research-report-ppt/SKILL.md`）

- 从观众视角出发，逻辑优先于设计；默认做“阅读型”PPT，一页一个主题。
- 按汇报性质选择章节结构；研究思路页必须画出真实的研究流程，所有箭头和关系都要有依据。
- 背景页交代问题和共同条件，结果页把图表、读数和判断放在一起。相同条件只写一次。
- 视觉规范：统一配色和字体、正文加粗，数学符号保留原有字重、不用动画和艺术字、符号用形状绘制、元素对齐、留白均匀。
- 生成后渲染检查；收到修改意见时逐页排查全稿的同类问题。

## 安装

把**整个** `research-report-ppt` 文件夹（含 `workbench/`）放进 agent 的 skills 目录：

- **Claude Code**：复制到 `~/.claude/skills/`（个人）或项目的 `.claude/skills/`。
- **其他支持 Agent Skills（SKILL.md）格式的 agent**：复制到该 agent 的 skills 目录。
- **不支持 skill 的 agent**：把 `SKILL.md` 的内容作为项目规则或指令提供给它，并让它能访问 `workbench/` 文件夹。
- **Claude.ai / Claude 桌面版**：把文件夹打包成 zip，在 设置 → Capabilities → Skills 中上传。网页对话不能运行本地服务，在这里会走“直接生成”。

工作台需要能运行本地命令（`python`）的 agent。

## 依赖

生成和检查 `.pptx` 时通常会用到：`python-pptx`、`PyMuPDF`（从 PDF 提取图片）、`Pillow`，以及 LibreOffice（渲染检查）。工作台基础功能仅需 Python 3.7 以上版本。导出原生公式另需支持 `--sandbox` 的 Pandoc，直接用 Python 脚本渲染公式还需 Node.js。

工作台内置 PptxGenJS 4.0.1（[MIT 许可](research-report-ppt/workbench/lib/pptxgenjs-LICENSE.txt)）和 MathJax 3.2.2（[Apache 2.0 许可](research-report-ppt/workbench/lib/mathjax-LICENSE.txt)）。

## 使用示例

- “用这篇论文做一份组会文献汇报 PPT”（附上 PDF）
- “帮我做一份关于『固态电池电解质』的研究现状汇报 PPT”（只给主题）

封面的学校名称和校徽是可替换参数，未提供时会留出占位。
