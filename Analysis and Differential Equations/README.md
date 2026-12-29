# Analysis and Differential Equations

*The Unfinished Way* · Analysis2077 · Schale Mathematical Archive

**本版从数学分析写到调和分析，笔记仍在续写。** 合卷计划已进入阶段 4。以下为完整候选稿，保留个人总序与七部的含解答正文，供审阅整体排版。

> **发布说明**：本仓库只提供 LaTeX 源码与静态素材，不包含 PDF 和 `output/` 下的本地构建产物；下文中的 `output/` 链接、预览图链接以及 `../../` 工作区路径需要在本地构建或原工作区中才有效。

## 阶段 4 · 七部合订候选稿

**4,102 页完整候选稿（PDF 未随仓库发布，需本地编译）**　[全书入口](Analysis-and-Differential-Equations.tex) · [页码索引与核验记录](CHECKS.md) · [总序中关于 Unfinished 的说明](frontmatter/preface.tex#L285)

| 查看内容 | 建议翻看的位置 |
|---|---|
| [总封面和七张扉页](output/previews/ADE-Candidate-Parts.png) | 夏莱封面、分部主题、长部名及校徽位置 |
| [全部总目录](output/previews/ADE-Candidate-Contents.png) | PDF 第 12–22 页，497 项从总序连续排到综合习题，页码列含四位数 |
| [六处分部交界](output/previews/ADE-Candidate-Boundaries.png) | 每两张并排显示前一部末页和下一部扉页，按行从左到右阅读 |
| [章首与综合习题](output/previews/ADE-Candidate-Chapters.png) | 每部各选一张章首，最后一张为无编号综合习题 |
| [总序、分部目录与正文](output/previews/ADE-Candidate-Reading.png) | 副标题说明、印刷页 999–1000、基础 PDE 与高级复分析的两页分部目录、题解和末页 |

预览下方同时标出 PDF 物理页序和印刷页码。封面为 PDF 第 1 页，个人总序在第 2–11 页。Part I 从第 23 页起，印刷页码为 1。此后 PDF 页序比印刷页码大 22。综合习题从 PDF 第 4,081 页开始。下方保留各阶段校样，单部页码独立计算。

[阶段 2 七部合订样稿](output/pdf/ADE-Sample.pdf) · [验收记录](CHECKS.md) · [七部统计与 SHA-256](inventory/stage3.csv) · [个人总序](frontmatter/preface.tex) · [续写说明](frontmatter/preface.tex#L285)

## 阶段 3 · 七份独立校样

点课程名打开含解答 PDF。每份都从扉页 1 起排，表中列出本部页码。预览图下方标有对应页序。

[查看基础 PDE 与高级复分析的目录调整前后对照](output/previews/ADE-Contents-Flow.png)。分部目录按条目顺序连续排版。数学分析和高级复分析的目录均从三页减为两页，导读及正文页码相应提前一页。

| 分部 PDF | 页数 | 分部目录 | 导读 | 正文 | 预览 | 工程 |
|---|---:|---:|---:|---:|---|---|
| [I 数学分析](output/pdf/ADE-Part-I.pdf) | 1,173 | 2–3 | 4–6 | 7–1,173 | [扉页与章首](output/previews/ADE-Part-I-Chapters.png) · [目录与内页](output/previews/ADE-Part-I-Reading.png) | [装配](parts/01-ma.tex) · [清单](inventory/ma-inputs.csv) |
| [II 常微分方程](output/pdf/ADE-Part-II.pdf) | 370 | 2 | 3–4 | 5–370 | [扉页与章首](output/previews/ADE-Part-II-Chapters.png) · [目录与内页](output/previews/ADE-Part-II-Reading.png) | [装配](parts/02-ode.tex) · [清单](inventory/ode-inputs.csv) |
| [III 基础偏微分方程](output/pdf/ADE-Part-III.pdf) | 292 | 2–3 | 4–5 | 6–292 | [扉页与章首](output/previews/ADE-Part-III-Chapters.png) · [目录与内页](output/previews/ADE-Part-III-Reading.png) | [装配](parts/03-bpde.tex) · [清单](inventory/bpde-inputs.csv) |
| [IV 高级复分析](output/pdf/ADE-Part-IV.pdf) | 726 | 2–3 | 4–5 | 6–726 | [扉页与章首](output/previews/ADE-Part-IV-Chapters.png) · [目录与内页](output/previews/ADE-Part-IV-Reading.png) | [装配](parts/04-aca.tex) · [清单](inventory/aca-inputs.csv) |
| [V 测度与积分](output/pdf/ADE-Part-V.pdf) | 304 | 2 | 3–5 | 6–304 | [扉页与章首](output/previews/ADE-Part-V-Chapters.png) · [目录与内页](output/previews/ADE-Part-V-Reading.png) | [装配](parts/05-mi.tex) · [清单](inventory/mi-inputs.csv) |
| [VI 泛函分析](output/pdf/ADE-Part-VI.pdf) | 762 | 2–3 | 4–7 | 8–762 | [扉页与章首](output/previews/ADE-Part-VI-Chapters.png) · [目录与内页](output/previews/ADE-Part-VI-Reading.png) | [装配](parts/06-fa.tex) · [清单](inventory/fa-inputs.csv) |
| [VII 调和分析](output/pdf/ADE-Part-VII.pdf) | 453 | 2–3 | 4–5 | 6–453 | [扉页与章首](output/previews/ADE-Part-VII-Chapters.png) · [目录与内页](output/previews/ADE-Part-VII-Reading.png) | [装配](parts/07-ha.tex) · [清单](inventory/ha-inputs.csv) |

- 数学分析第 999–1,000 页可看四位数页码。常微分方程第 334 页的阅读路线可跳到第 3、4、5 章。
- 基础偏微分方程第 37–60 页可看第 2 章图形。高级复分析第 547 页有三处定理、命题链接，第 603 页可看习题 12.39 的四问。
- 测度与积分第 5 页为阅读指引。泛函分析第 635–636 页为第 11 章与续篇的衔接。
- 调和分析第 432 页进入无编号的 *Comprehensive Exercises*。C.1–C.38 及解答分四组，从第 432、438、444、449 页开始。可用书签定位到每道题。

## 阶段 2 · 已确认的七部样稿

样稿共 343 页。下文及预览图下方的数字均为 PDF 物理页序，从封面算第 1 页。阅读器也可按印刷页码或书签定位。

| 预览 | 适合查看的地方 |
|---|---|
| [封面与七部扉页](output/previews/ADE-Parts.png) | 书名断行、七张底图、标题框与校徽的位置 |
| [总序、两级目录和导读](output/previews/ADE-Reading.png) | 第 6 页解释 *Unfinished*，第 12–13 页为总目录。第 282–284 页连看调和分析分部目录和两页导读 |
| [章首与综合题](output/previews/ADE-Chapters.png) | 七个第一章、数分第 14 章和高复第 13 章的长人物卡、调和第 8 章长标题及 C.1–C.3 |
| [七部数学正文与解答](output/previews/ADE-Math.png) | 各部配色、定义与证明、公式和图形、题解、页眉页脚与水印 |

七个第一章均完整收录。另三个编号章只展示章首。导读按整册范围保留，[样稿未收录的 26 处引用](inventory/sample-external.csv)显示原编号，暂不跳转。

## 阅读和查找

| 想核对的内容 | 说明和明细 |
|---|---|
| 七门课的正式入口与收录边界 | [正文清单](INVENTORY.md) · [七册入口](inventory/volumes.csv) · [74 份输入](inventory/inputs.csv) |
| 章、节、分册页码与内容数量 | [章名](inventory/chapters.csv) · [节名](inventory/sections.csv) · [数学环境](inventory/environments.csv) |
| 分部前言转导读 | [导读标题和 30 项阅读指引](inventory/guides.csv) · [16 个引用及原落点](inventory/guide-links.csv) |
| 标号和引用 | [处置原则](REFERENCES.md) · [7,001 条标签](inventory/labels.csv) · [69 处改名记录](inventory/reference-changes.csv) |
| 章图、人物卡与调和图形 | [素材说明](ASSETS.md) · [目标清单](inventory/assets.csv) · [章首落点](inventory/asset-openings.csv) · [同路径比对](inventory/asset-comparisons.csv) |
| 模板和各册专用设置 | [依赖说明](DEPENDENCIES.md) · [依赖、处置和待验项](inventory/dependencies.csv) |
| 定稿版本与本工程已有文件 | [分册与总序来源](inventory/source-files.csv) · [合订模板和公共文件](inventory/foundation.csv) |

明细为 UTF-8 CSV。源路径从[工作区](../../)起算，目标路径从本目录起算。节号、公式号和题号应按文本读取，避免 1.10 变成 1.1。阶段 1 清单中的页码和链接目标来自各分册，合订样稿的页码见[阶段记录](CHECKS.md)。

## 复编完整候选稿

在工程根目录运行。使用 TeX Live 2026、XeLaTeX 和 latexmk。建议为全书单设 `build/candidate`，保留样稿与七份单部校样的构建记录。PDF 核验和预览使用 Python 3、pypdf、Pillow 与 Poppler。比对程序同时读取 [阶段 3 清单](inventory/stage3.csv)、七份单部 PDF 和辅助文件。

```powershell
latexmk -xelatex -halt-on-error -interaction=nonstopmode -file-line-error -recorder -time -outdir=build/candidate Analysis-and-Differential-Equations.tex
if ($LASTEXITCODE) { throw 'Candidate build' }
python -B tools/check-candidate-labels.py
if ($LASTEXITCODE) { throw 'Labels' }
python -B tools/check-sample.py --candidate
if ($LASTEXITCODE) { throw 'Contents and navigation' }
python -B tools/compare-candidate.py
if ($LASTEXITCODE) { throw 'Guide and chapter text' }
python -B tools/candidate-preview.py
```

[全书入口](Analysis-and-Differential-Equations.tex)在总封面后重启罗马页码，总序和总目录接排到正文前。进入 Part I 时启用阿拉伯页码，各部只重置章节编号。总目录沿用样稿的 1.13 倍行距，取消样稿原先在 Part V 前的指定换页。条目随内容长度自动换页，分部的个别行距设置只作用于对应的分部目录。

构建文件位于 `build/candidate/`。检查表和预览图位于 `build/review/candidate/`。其中 `locations.csv` 记录各部的页码范围，`contents.csv` 记录每一张目录页的首尾条目和链接数，`labels.csv` 对照单部与全书标签，`comparison.csv` 分列导读、章节及综合习题的逐页文字比对结果。所有命令均保留 `output/` 下的阅稿文件。

## 静态复核

在本目录执行以下命令可检查阶段 1 清单、阶段 2 样稿选材和阶段 3 七部的正文与素材。最后一行用 Python 3 标准库比对七份现有的构建记录、辅助文件和交付 PDF。所有命令均为只读检查，不调用 TeX。

```powershell
node tools/check.mjs
node tools/stage-sample.mjs --check
foreach ($course in 'ma','ode','bpde','aca','mi','fa','ha') {
  node "tools/stage-$course.mjs" --check
  if ($LASTEXITCODE) { throw $course }
  node "tools/stage-$course-assets.mjs" --check
  if ($LASTEXITCODE) { throw $course }
}
python -B tools/check-stage3.py
```

[总检查](tools/check.mjs)依次读取[正文](tools/audit-content.mjs)、[版本与导读](tools/audit-baseline.mjs)、[标签](tools/audit-references.mjs)、[素材](tools/audit-assets.mjs)，并验证依赖表列出的来源文件及行号。静态核查依赖七册已有的 build/full、output/pdf、原始长序、模板库与旧总书。未来独立复编包不应依赖这些工作区路径。

分册有修订时先用上述命令查看差异。更新相应定稿和验收记录后，再调整脚本中本版的预期范围。单项脚本的 `--write` 只更新各自管理的表，先更新正文表，再更新版本与导读表。依赖表中的编辑判断须复核后更新，不能只替换哈希值。

## 单独复编 Part I、III、IV、V、VI 中的一部

下例只编译基础偏微分方程。把 `$part` 改为表中的其他部号即可切换。需要 XeLaTeX、latexmk、Python 3、pypdf、Pillow 和 Poppler。比对时保留定稿原册的 PDF 和辅助文件。

```powershell
$part = 'III'
$tests = @{ I = 'ma'; III = 'bpde'; IV = 'aca-details'; V = 'mi'; VI = 'fa-special' }
if (-not $tests.ContainsKey($part)) { throw $part }
$folder = 'part-' + $part.ToLowerInvariant()
latexmk -xelatex -halt-on-error -interaction=nonstopmode -file-line-error "-outdir=build/$folder" "ADE-Part-$part.tex"
if ($LASTEXITCODE) { throw $part }
python -B tools/check-sample.py "--$folder"
if ($LASTEXITCODE) { throw $part }
python -B "tools/check-$($tests[$part]).py"
```

新的校样位于相应的 `build/part-*/`。核对报告在 `build/review/` 下按课程缩写分开存放。[逐页检查](tools/check-sample.py)与[分册比对](tools/check_parts.py)共同核对布局、目录、书签、链接、标签、图像及导读和正文的文字。专项脚本另查各部在[合卷计划](../../Book合卷计划.md)中列出的重点。

需要更新分册副本时，用对应的 `stage-课程缩写.mjs --write` 重建正文与本部清单，用 `stage-课程缩写-assets.mjs --write` 补齐缺失素材。[共用脚本](tools/stage-course.mjs)按来源和行号调整冲突键，反向恢复后与定稿逐字节比对。复编不会自动覆盖 `output/`。验收并更新校样和预览后，运行 `python -B tools/check-stage3.py --write` 刷新统计表。

完整候选稿使用上表的装配文件。部号与页码由外层入口维护。先加载 [ade-preamble](config/ade-preamble.tex) 和 [ade-layout](config/ade-layout.tex)，再于读取总目录前加载 [数分](config/ade-ma.tex)和[调和](config/ade-serika.tex)的适配文件。各部目录随内容自动分页，章标题和首节一起排。[高级复分析](parts/04-aca.tex)只在分部目录条目内使用 0.91 倍行距，字号、总目录与正文间距保持原设定。样稿的跳章和外部编号表仅供阶段 2 使用。

## 只复编 Part VII

[局部入口](ADE-Part-VII.tex)设定部号和起始页码。[分部装配](parts/07-ha.tex)引入两页导读、九章及无编号综合习题，沿用[共用的调和分析配置](config/ade-serika.tex)。分部目录自然接排至第 5 章末，次页从第 6 章开始。完整正文不读取样稿的外部编号表。

如需从定稿重新汇集，运行 `node tools/stage-ha.mjs --write` 重建[十份正文及其清单](inventory/ha-inputs.csv)，运行 `node tools/stage-ha-assets.mjs --write` 补齐缺失图片和图源。以下命令需要 XeLaTeX、latexmk、Python 3、pypdf、Pillow 和 Poppler，以及分册既有定稿和辅助文件。

```powershell
latexmk -xelatex -halt-on-error -interaction=nonstopmode -file-line-error -outdir=build/part-vii ADE-Part-VII.tex
python -B tools/check-sample.py --part-vii
python -B tools/check-ha-references.py
python -B tools/check-ha-navigation.py
python -B tools/compare-ha.py
```

编译结果在 `build/part-vii/`，检查报告在 `build/review/ha/`。其中 `summary.txt` 汇总版面和目录，`refs.csv` 核对导读和正文引用，`navigation.csv` 对照两版的跳转位置，`compare.txt` 列出分章文字、公式和题解的比对结果。复编不会覆盖 `output/`。

## 只复编 Part II

[分部装配文件](parts/02-ode.tex)可直接用于后续合卷。它从合卷取得部号和页码，依次接入导读和[七章副本](inventory/ode-inputs.csv)。[局部入口](ADE-Part-II.tex)负责将部号预置为 II，从扉页起计页并加水印。与样稿共用[导言区](config/ade-preamble.tex)及[分部排版](config/ade-layout.tex)。局部校样不加载样稿的编号替代表。重新汇集时运行 `node tools/stage-ode.mjs --write` 和 `node tools/stage-ode-assets.mjs --write`，前者重建七章与清单，后者仅补齐缺失图片。

在本目录用 XeLaTeX、latexmk、Python 3、pypdf、Pillow 和 Poppler 执行。核验依赖定稿原册的既有 PDF、辅助文件与静态清单。

```powershell
latexmk -xelatex -halt-on-error -interaction=nonstopmode -file-line-error -outdir=build/part-ii ADE-Part-II.tex
python -B tools/check-sample.py --part-ii
python -B tools/check-ode-references.py
python -B tools/compare-ode.py
```

编译结果在 `build/part-ii/`，检查报告在 `build/review/ode/`。其中 `summary.txt` 汇总版面与导航，`refs.csv` 并列原册与校样的正文链接，`compare.txt` 列出逐章文字比对结果。常规复编不会覆盖 `output/`。

## 只复编七部样稿

样稿入口为 [ADE-Sample.tex](ADE-Sample.tex)。[样稿排版](config/sample-layout.tex)和[调和分析适配](config/ade-serika.tex)在本工程维护。生成的[正文、导读、图源与样式副本](inventory/sample-inputs.csv)已备齐。需要从已核对的分册重新汇集时才运行 `node tools/stage-sample.mjs --write`，该命令会覆盖样稿生成文件。请在分册或生成脚本中维护这些内容。

以下命令使用 TeX Live 2026、XeLaTeX 和 latexmk。检查脚本需要 Python 3、pypdf、Pillow 及 Poppler 的 pdfinfo 和 pdftotext。渲染预览另需 pdftoppm。

```powershell
latexmk -xelatex -halt-on-error -interaction=nonstopmode -file-line-error -outdir=build/sample ADE-Sample.tex
python -B tools/check-sample.py
```

编译结果在 `build/sample/`，核验摘要、逐页记录、链接、书签和目标表在 `build/review/checks/`。预览由 [sample-preview.py](tools/sample-preview.py) 按 PDF 物理页序生成。复编不会自动替换 `output/` 下的阅稿文件。样稿专用的总目录分页、跳章设置和外部编号表只用于本次选材。

[模板许可](LICENSE) · [素材声明](ASSETS_NOTICE.md) · [芹香插图来源](SERIKA_ASSETS.md)
