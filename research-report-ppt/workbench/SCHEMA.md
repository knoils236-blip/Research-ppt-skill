# 科研PPT工作台：deck.json 格式与 AI 协作约定

工作台和 AI 助手通过同一个 `deck.json` 协作：

- 用户在工作台里的每次改动都会实时写回 `deck.json`，包括文字、格式、位置、表达方式、批注和请求。
- `serve.py` 同时在同目录生成 `feedback.md`，列出待处理事项。
- AI 助手改完 `deck.json` 后，工作台约 1.5 秒内自动刷新，用户可以对比修改前后，也可以撤销。

## 启动

```bash
python <skill目录>/workbench/serve.py <输出目录>/deck.json --no-browser
# 终端打印 http://127.0.0.1:8765/ ，用 agent 自带的浏览器打开；没有内置浏览器就去掉 --no-browser
```

- 端口被占用时，服务会自动往后找一个空闲端口。请以终端打印的地址为准。
- 只用 Python 标准库，不需要安装任何依赖。
- 导出的 `.pptx`、演讲稿 `.md`、用户上传的图片（`assets/`）都保存在 `deck.json` 所在的文件夹。

## 顶层结构

```json
{
  "meta": {"title": "汇报题目", "school": "XX大学", "kind": "文献汇报", "reporter": "张三", "date": "2026/12/12", "logo": "素材id或空",
           "style": "navy 或 blue", "label": "答辩PPT", "field": "研究方向"},
  "chapters": ["研究背景与关键问题", "研究思路与方法", "结果与分析", "总结与展望"],
  "assets": {"f1": {"src": "fig/f1.jpg", "cap": "图1 ……（写清这张图说明了什么）"}},
  "slides": [ ... ],
  "notes": [ ... ],
  "requests": [ ... ]
}
```

- `meta.style` 选择版式风格：
  - `navy`：藏青学术风，是默认值。
  - `blue`：蓝色答辩风。页眉显示“节号 + 页面标题”，右侧写 `meta.label`；封面和致谢页用 `defense` 版式；封面显示 `meta.field`（研究方向）。
- `assets.src` 是相对 `deck.json` 所在目录的路径。也可以用 `data:` URL，但会让文件很大，不推荐。
- 图片请用 PDF 原图或 200–300 dpi 的裁图。

## 页面 slides[]

每页都有一个 `id`，必须唯一，而且不能改，因为批注靠它定位页面。

| type | 字段 |
|---|---|
| `cover` | `layout`: `band` / `defense`（蓝色答辩风）/ `left` / `top` / `minimal` |
| `outline` | `cur`: 当前章节序号；`layout`: `boxes` / `cards` / `line` / `split` |
| `ending` | `layout`: `classic` / `defense`（蓝色答辩风）/ `band` / `split` / `minimal` |
| `content` | 见下 |

内容页的结构如下：

```json
{"id": "s9", "type": "content", "ch": 2, "layout": "row",
 "summary": {"key": "关键发现", "text": "写结论的关键句"},
 "panels": [ ... ], "links": [1, 0], "widths": [0.4, 0.6],
 "bar": "底部结论条，可空", "talk": "本页讲稿"}
```

- `title`：蓝色答辩风的页面标题，页眉显示为“1.1 研究背景”这种形式，节号会自动编排。不写时用章节名。
- 蓝色答辩风的 `summary` 有两种显示方式：
  - `key` 为空时，显示成红字关键句条；
  - `key` 写成“内容一”这类文字时，显示成蓝色标题条，形如“内容一：标题”，标题为黄字。
- `layout` 决定模块怎么排：`row` 并列、`mainL` 左主右次、`mainR` 右主左次、`stack` 上一下多、`grid` 双列。
- `links[k]` 等于 1 时，在模块 k 和 k+1 之间画红色箭头。只有原文里确实有先后、输入或验证关系时才能画。

`panels[]` 中每个模块写 `title`，再按需要组合下面这些字段：

| 字段 | 含义 |
|---|---|
| `fig` | 素材 id |
| `items` | 要点数组。每条不超过 30 字，每个模块不超过 4 条 |
| `marker: "tri"` | 用三角形代替方框，适合写展望 |
| `note` | 红框说明 |
| `table` | `{rows: [[表头…], […]], red: [[行, 列]]}` |
| `kpis` | `[{v: "−35.4%", l: "柔度", s: "1.1974 → 0.7739", hot: true}]` |
| `steps` + `links` + `dir: "v"` | 因果链或流程，`links` 写在箭头上的连接词 |
| `badges` + `nonum` | 编号要点 |
| `flow` | `{stages: [{label, loop?, steps: [{t, d, fig?}]}], links: []}`，画论文真实的多阶段流程和迭代回路 |
| `rows` | 三行式：`[{tag: "核心目标", text}, {tag: "研究内容", fig?, items}, {tag: "预期成果", text, hot: true}]`，用于答辩的研究内容页，`hot` 表示红色标签。用 rows 的模块不需要 `title` |
| `style: "tab"` | 页签式标题 |
| `hl: true` | 红框强调这个模块 |

文字字段既可以是纯文本，也可以是带格式的 HTML 片段。HTML 片段只能用 `<span style="color / background-color / font-size / font-family / font-weight / font-style / text-decoration">` 和 `<br>`。

## 工作台写入的字段（AI 修改时要保留）

| 字段 | 含义 |
|---|---|
| `slide.st` | 整个元素的格式，键是元素路径（如 `"summary.text"`、`"panels.0.items.1"`、`"bar"`），值是 `{fs: 字号pt, ff: 字体, color, b: 加粗, i, u, s, hl: 高亮色, al: "left"/"center"/"right", fill: 填充色, line: 边框色, k: 整体缩放}` |
| `slide.pos` | 用户拖动过的元素位置 `{"panels.2": {x, y, w, h}}`，单位是 1280×720 画布上的像素 |
| `slide.free` | 插入的元素 `[{id, k: "text"/"rect"/"round"/"oval"/"arrow"/"line"/"img", x, y, w, h, html?, fill?, line?, fig?, back?, st?}]` |
| `slide.variants` | 这一页的其他表达方式 `[{name, why, by: "ai"/"prev", s: {layout, panels, widths?, links?, bar?}}]` |

如果你重组了某页的模块（`panels` 的顺序或数量变了），旧的 `st` 和 `pos` 可能对不上，可以删掉，并在 `reply` 里说明。

## 批注 notes[] 和请求 requests[]

```json
{"id": "n1", "slide": "s9", "t": "panels.1.fig", "label": "模块“…”的图片", "text": "图片太小，放大", "st": "queued", "reply": ""}
{"id": "r1", "kind": "variants", "slide": "s9", "page": 9, "text": "方向：做成因果链", "st": "queued"}
```

- `notes.t` 是批注指向的元素路径，空字符串表示整页。
- `notes.st` 的取值：
  - `open`：用户还没发送。只有用户要求“处理所有批注”时才处理。
  - `queued`：已经交给 AI。
  - `done`：已经处理。
- `requests.kind` 的取值：
  - `edit`：按 `text` 修改这一页。
  - `notes`：处理已交给 AI 的批注。
  - `variants`：给这一页设计 3 种新的表达方式，写进 `slide.variants`，并标 `by: "ai"`。
  - `talk`：写讲稿，写进 `slide.talk`；`slide` 为空时写全部页。
  - `fix`：按体检规则逐页修改全稿的同类问题。
  - `story`：检查全稿逻辑线，把建议写成各页的批注（`by: "ai"`，`st: "open"`）。

## AI 处理流程

1. 先读 `feedback.md` 看有哪些待办，再读 `deck.json`。
2. 按 research-report-ppt skill 的规则修改 `slides`：
   - 不编造数据，不虚构关系。
   - 关键句写结论。
   - 一页一个主题。
   - 不放孤立单句。
   - 修改意见要逐页排查全稿的同类问题。
3. 把处理过的 `notes` 和 `requests` 的 `st` 改为 `"done"`，并写一句 `reply` 说明改了什么。
4. 用一次完整写入保存 `deck.json`：先写临时文件，再改名覆盖。工作台会自动刷新。
5. 在对话里告诉用户改了哪些页。

“表达方式”（variants）是用另一种方法呈现同一页内容，不是把模块左右、上下换位置。可以用的形式有：

- 因果链或流程：必须有原文依据
- 对比表格
- 数据卡片
- 图表主导加关键句
- 编号要点
- 问题—方法—结果

内容只能用页面已有的信息和素材库里的图。
