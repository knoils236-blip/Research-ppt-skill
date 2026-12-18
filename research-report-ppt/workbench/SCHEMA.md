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
- 预览和高清图片导出只需要 Python 标准库。本地导出原生数学公式另用 Pandoc。
- 导出的 `.pptx`、演讲稿 `.md`、用户上传的图片（`assets/`）都保存在 `deck.json` 所在的文件夹。

## 顶层结构

```json
{
  "meta": {"title": "汇报题目", "school": "XX大学", "kind": "文献汇报", "reporter": "张三", "date": "2026/12/12", "logo": "素材id或空",
           "style": "navy、blue 或 atlas", "label": "答辩PPT", "field": "研究方向"},
  "chapters": ["研究背景与关键问题", "研究思路与方法", "结果与分析", "总结与展望"],
  "assets": {"f1": {"src": "fig/f1.jpg", "cap": "图1 ……（写清这张图说明了什么）"}},
  "slides": [ ... ],
  "notes": [ ... ],
  "requests": [ ... ]
}
```

- `meta.style` 选择版式风格：
  - `navy`：藏青学术风，是默认值。
  - `atlas`：图文答辩风。全稿主题色 `meta.palette` 取 `ocean`（默认）、`indigo`、`plum`、`jade`。页眉 `meta.head` 取 `badge`（默认）、`band`、`center`、`split`。页眉右侧优先取 `meta.label`，空时用 `meta.kind`，居中式仅保留页码。
  - `blue`：蓝色答辩风。页眉显示“节号 + 页面标题”，右侧写 `meta.label`；封面和致谢页用 `defense` 版式；封面显示 `meta.field`（研究方向）。
- `assets.src` 是相对 `deck.json` 所在目录的路径。也可以用 `data:` URL，但会让文件很大，不推荐。
- 图片请用 PDF 原图或 200–300 dpi 的裁图。

## 页面 slides[]

内容页的 `ch` 和提纲的 `cur` 都从 0 开始。每页都有一个 `id`，必须唯一，而且不能改，因为批注靠它定位页面。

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

- `title`：蓝色答辩风与图文答辩风的页面标题，页眉显示为“1.1 研究背景”这种形式，节号会自动编排。不写时用章节名。
- 蓝色答辩风的 `summary` 有两种显示方式：
  - `key` 为空时，显示成红字关键句条；
  - `key` 写成“内容一”这类文字时，显示成蓝色标题条，形如“内容一：标题”，标题为黄字。
- 普通图文页优先用 `layout: "auto"`。保留原来的手动布局，`row` 并列、`mainL` 左主右次、`mainR` 右主左次、`stack` 上一下多、`grid` 双列。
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

## 图文版式、组图和标注

[图文答辩示例](../references/atlas.json)和[章节式示例](../references/academic.json) 可复制到独立输出目录，用 serve.py 打开。示例图片来自工作台已有 fig 目录。新稿必须使用新稿自己的素材。选择依据和位置比例见[版式指南](../references/video-layouts.md)。

A、B、C 均可选下列 `layout`，页眉和配色跟随全稿。C 也支持原有排列。内容页在“版式”或“编辑”选择全稿风格；在“编辑”中选择本页模块排列。不满足模块数时先增删模块。普通 `row` 的 `links` 不用于新布局。

| layout | panels 顺序与数量 | 其他字段 |
|---|---|---|
| matrix | 5 块，核心逻辑、左上、右上、左下、右下 | `axis` 是下区竖题，`via` 为三条可选关系词 |
| focus | 3 块，左侧、主图、右侧 | 主图占一半 |
| timeline | 2–5 个有先后的阶段 | 每块用 `tag` 写日期或阶段 |
| tasks | 1 个共同目标与 2–4 个分课题 | 首块可配横图 |
| bridge | 2 个对照组 | `axis` 写共同维度，留空只画分隔线 |
| terrace | 5 块，先上排三块再下排两块 | 适合下排宽图 |
| tracks | 2–4 个水平带 | 左侧说明，右侧图组 |
| ledger | 首块为 `table`，其后 1–5 个图组 | 填 `axis` 后首列作行名，表格列数须与模块数相等，图片与数据列对齐；不填则下排等分 |
| profile | 左侧概况和右侧 1–4 项 | 第一块宜用竖图 |

- C 的 `summary.key` 留空时居中红字，填写时用主色标签和正文。内容页 `source` 是单行可编辑出处，自动给底条留空间。主题模式仍需在图旁写对应编号。
- 普通模块可选 `tag`（短标签）、`result`（图组结论）、`fig`（主素材）、`extraFigs`（附图 id 数组，须有主图）、`cols`（正整数列数，省略则 1–3 张单排，更多取平方根向上取整）。例如 `{"title":"实用区间和全域区间","fig":"f11","extraFigs":["f12"],"cols":2}`。每张图独立等比缩放。原来的 `rows`、`flow` 内部图片仍用各自字段。图注与来源编号写在可见的标题、要点或局部结论，`assets.cap` 用于素材说明。
- `matrix` 的 `via` 依次对应 panels 的 1→2、2→3、3→4。缺省时不连线，`["几何模型","","密度场"]` 只画两条横线。第一块为 panels[0]，其余四块宜各用短标签、任务名和一条短句。修改任务顺序时重新核对每一条连线。
- 批注路径可以指向 `panels.0.extraFigs.1`（第 3 张图）、`panels.1.tag`、`panels.2.result`、`via.0`、`axis` 或 `source`。调整组图顺序后核对批注和格式路径。

## 按图文内容排布

`auto` 适合 1–6 个普通证据组，按预定阅读顺序写入 `panels`，不要提前分配格数。载入本地 deck.json 或导入时，含图且没有指定排列、手动位置或旧版连接的普通页面默认使用此方式。明确写出的原布局不改。可从[四个实例](../references/dense.json)观察结果。

```json
{
  "id":"comparison", "type":"content", "ch":0, "layout":"auto",
  "title":"相同工况下的位移",
  "panels":[
    {"title":"均匀填充","fig":"f13","compare":"位移","result":"最大位移 1.8315 mm"},
    {"title":"变密度填充","fig":"f11","compare":"位移","result":"最大位移 0.9351 mm"}
  ]
}
```

- `lead: true` 提高主图面积的优先级。相邻的 `compare` 填相同非空字符串，将它们放在同一行或同一列，尽量等宽或等高。先确认工况、尺度、表头和单位可比。组名不印在页面上。
- 对确有传递的相邻项填写 `arrows.to2`、`arrows.to3` 等依据。相连项会留在同一行或列，从左往右或从上往下画。纯对照不连。长链放不下时分段，分支、反馈、指定结构用专门组件或自行设计。
- 工作台会比较不同横排和竖排分组，按图的长宽、可读下限、图注、公式和表格需求分配空间。换原图后等载入完成再检查。手动 `pos` 覆盖自动位置，需要重新试排时恢复默认位置。复杂的 `rows, flow, steps, badges, kpis` 沿用原组件。
- `density` 检查大块闲置的图位、重复说明、标题下无实际内容、对照组缺少邻项、表头差异和多层条件。它无法判断学术含义，也不会自动补数据。横图和纵图应改变空间分配。不要以填满整页为目标。

## 章节式布局与连线

以下版式在“编辑 → 模块排列”中选择，沿用全稿页眉和主色。使用普通模块的 `title, tag, fig, extraFigs, cols, items, result, table, note`。包含 `flow, rows, steps, badges, kpis` 的复杂模块保留在原有布局中，混入下列版式时暂按网格显示。图下已说明判断时 `summary` 和 `bar` 可省。研究内容页可用任务题签直接开始。

| layout | panels 数量与顺序 | 关系字段与画法 |
|---|---|---|
| converge | 3，左侧、目标、右侧 | `bands` 为 1–2 行 `{left,text,right}`，每行两侧共同限定中间目标，填齐才画内向箭头。下方两翼分别用 `arrows.left/right`。 |
| purpose | 4–6，前两块为目标，余下为样本图带 | `tag` 作外侧竖签。`arrows.joint` 表示两项共同支撑时画加号。 |
| gap | 3，已知方向两项、待解问题一项 | `problem` 核心问题，`axis` 左页签，`limits` 为 1–3 条明确指向待解问题的不足，每条排在箭头内。 |
| route | 3，左组、核心图表、右组 | `phases` 为 3–5 项路线。左右证据向下归纳分别填 `arrows.left/right`，只有存在 `bar` 才画。 |
| studies | 3–6，按行排序，超过三项分两行 | `arrows.to2` 表示第 1 项到第 2 项，依次类推。禁止跨行。六项时只用 to2、to3、to5、to6。 |
| plates | 2，双栏图版 | `arrows.forward` 向右，`reverse` 向左。两项分别有据才能双向。题签折角不表示数据关系。 |
| inspect | 2，左主图，右表格或编号解释 | 左区约占 65%。方向键同 plates。仅作说明时留空。 |
| detail | 1，单幅通栏 | 适合一行完整子图，可附三列对应读数表。 |
| synthesis | 3，左主图、右上、右下 | 可选 `trace`，3 或 5 个字符串，按对象、关系词、对象交替排列。 |
| stages | 3–5，按真实先后 | 时间轴或里程碑，阶段写在 `tag`。无时间或阶段依据时用 sequence 并列。 |
| sequence | 2–4，技术链或平行指标 | 连接键同 studies，仅一行。空时收窄中缝，按并列结果排。 |

普通连接示例为 `"arrows":{"to2":"由单元相对密度反求杆件半径","to3":"按各处杆径重构点阵"}`。值是核对依据，悬停可查，不印在图上。空字符串不画。条件汇聚、缺口箭头、底部传递关系由 bands、limits、trace 自身的内容决定。先清空连线依据再换序，换图后核对起止对象。原有 matrix 的 via、row 的 links 和 flow 的回路继续使用原字段。

## 图像尺寸与体检

在 assets 的条目上添加可选字段，如 `{"src":"fig/load.png","cap":"图 9 悬臂梁边界条件","role":"diagram","minWidth":730}`。尺寸单位为 1280 × 720 画布上的 px，按等比缩放后的实际图像计算。素材类型对全稿生效，未写时按图注推测，未识别时以 250 × 120 提醒。

| role | 初始最低宽 × 高 | 适用 |
|---|---|---|
| plot | 520 × 245 | 曲线、柱图、拟合 |
| composite | 760 × 225 | 多子图、多色标 |
| diagram | 540 × 205 | 带载荷、尺寸或连接标注的图 |
| photo | 225 × 105 | 只看外形的试样或装置 |
| icon | 无尺寸提醒 | 无须读数的小标识 |

`minWidth` 和 `minHeight` 可按图中最细的必要标注分别指定。不要为消除告警而调低门槛。横向形貌图可以按其比例设值。`smallfig` 提示图太小、窄行误放或宽区内悬空，`lowres` 提示导出物理尺寸下不足 150 dpi。两类检查独立，均不阻止导出。工作台无法理解图文的学术关系或自动辨认每个刻度。按[整页读图检查](../references/reading-layouts.md)复核，清晰度不足时重新提取原图或转录原表数据。

## 数学公式

普通内容模块用 `equations` 字符串数组，默认 24 磅，按数组顺序排在图表前。适合与标题、要点和表格联动。不要在 `rows`、`flow`、`steps`、`kpis`、`badges` 这类专用模块中嵌套。独立公式用 `slide.free`，坐标在 1280 × 720 画布上，需预留空白并检查重叠。

```json
{
  "title": "由特征值求固有频率",
  "equations": ["\\mathbf{K}\\boldsymbol{\\phi}_i=\\lambda_i\\mathbf{M}\\boldsymbol{\\phi}_i", "f_i=\\frac{\\sqrt{\\lambda_i}}{2\\pi}"],
  "mathSize": 26,
  "items": ["特征值等于圆频率的平方，频率以 Hz 表示。"]
}
```

```json
{"id":"eq1","k":"math","tex":"\\frac{E^{\\ast}}{E_s}=C_1\\bar{\\rho}^{n_1}","mathSize":26,"x":360,"y":220,"w":560,"h":135}
```

JSON 文件中 `\\` 表示一个反斜杠，矩阵换行写作 `\\\\`。编辑面板直接输入 LaTeX，模块内多式之间留空行。正文不解析行内公式。字号控件接受 12–72 磅，建议主式 24–30 磅。体检提示低于约 16 磅、被缩到指定字号的 88% 以下或超出边界的公式。语法错误会阻止导出。

`meta.mathMode` 缺省为 `"native"`，本地服务借助 Pandoc 转为 Office 数学公式，带 PNG 备用图。多行对齐或原生转换不可用时，该式保留为图片。选 `"image"` 让全稿公式只用高清 PNG。两种模式保留 LaTeX 替代文字。批注路径为 `panels.0.equations.0` 或 `free.0`。换版、修改批注时保留原式、字号与模式，逐一核对图表对应关系。详见[公式指南](../references/equations.md)和[完整样例](../references/equations.json)。

## 工作台写入的字段（AI 修改时要保留）

| 字段 | 含义 |
|---|---|
| `slide.st` | 整个元素的格式，键是元素路径（如 `"summary.text"`、`"panels.0.items.1"`、`"bar"`），值是 `{fs: 字号pt, ff: 字体, color, b: 加粗, i, u, s, hl: 高亮色, al: "left"/"center"/"right", fill: 填充色, line: 边框色, k: 整体缩放}` |
| `slide.pos` | 用户拖动过的元素位置 `{"panels.2": {x, y, w, h}}`，单位是 1280×720 画布上的像素 |
| `slide.free` | 插入的元素 `[{id, k: "text"/"rect"/"round"/"oval"/"arrow"/"line"/"img"/"math", x, y, w, h, tex?, mathSize?, html?, fill?, line?, fig?, back?, st?}]` |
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
   - 关键句写具体观察或结论。对 smallfig 逐项核对来源、邻近文字和实际显示尺寸，换版或拆页后重查。保留用户的原图、原数字和批注指向。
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
