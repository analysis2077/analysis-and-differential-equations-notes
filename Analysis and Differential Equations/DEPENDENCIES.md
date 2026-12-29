# 合卷依赖核查

[合卷计划](../../Book合卷计划.md) · [依赖明细](inventory/dependencies.csv) · [合卷类](ba-book.cls) · [09 合卷模板](../../BlueArchiveMathTemplate/book/09-All-in-One/README.md)

下表记录阶段 1 的静态核查和当时拟定的适配方案。阶段 2 已确认样稿。阶段 3 已分部验证页眉适宽、路线徽章、带图无编号章和数学字号，详见[验收记录](CHECKS.md)和[各部配置](README.md)。阶段 4 已在同一份合订 PDF 中核对总目录、七份分部目录、连续页码和链接。

## 需要先解决的差异

| 使用处 | 静态核查结果 | 样稿处理与检查 |
|---|---|---|
| I 的[长页眉](../Mathematical%20Analysis/config/ma-layout.tex#L4) | 依赖单课[封面模块](../Mathematical%20Analysis/config/ba-cover.sty#L7)的 `\BA@FitLine`。合卷只有名称不同的 [`\SK@FitLine`](config/ba-serika-cover.sty#L9) | 提取适宽逻辑，给页眉及调和章题共用。目录、书签保留全称 |
| VII 的[三步路线](../Harmonic%20Analysis/config/ha-notes.sty#L19) | 单课提供独立[徽章命令](../Harmonic%20Analysis/config/ba-archive.sty#L162) `\BA@CheckpointBadge`。合卷 [`\BACheckpoint`](config/ba-archive.sty#L162) 内联绘制 | 仅补独立徽章，保留 2.15 em 悬挂缩进。九张人物卡各看三行 |
| VII 的[综合习题](../Harmonic%20Analysis/chapters/serika/10-comprehensive-exercises.tex#L6) | [合卷星号章](config/ba-chapters.sty#L349)忽略可选图片，也未代为登记目录。[分册](../Harmonic%20Analysis/config/ba-chapters.sty#L95)单独处理有图的无编号章 | 只扩展有图分支，保留第 10 张 JPG、页眉、目标和两级目录。无图星号章仍用于总目录。综合题不增加章号 |
| 七册入口 | 单课 `\BAExamplesfalse` 在合卷类中没有定义。分册入口还会重设元数据、页码、页眉和目录 | 依整册入口提取依赖和输入顺序，排除单课入口外框。合卷只设一次标题、总封面、页码转换和水印 |

## 数学字号和字符映射

本机 TeX Live 2026 的 latex.ltx 第 10660–10663 行将 `\DeclareMathSizes` 限于导言。各部正文开头不能直接执行这些声明。以下数字依次为数学正文、上下标和二级上下标的设计字号，单位为 pt。

| 使用位置 | I | V | VI |
|---|---|---|---|
| 23 pt 章题 | 20.74 / 14.4 / 10 | 24.88 / 17.28 / 12 | 24.88 / 17.28 / 12 |
| 9.5 pt 任务栏 | 无专门声明 | 9 / 7 / 5 | 10 / 7 / 5 |

[VII 入口](../Harmonic%20Analysis/Harmonic-Analysis.tex#L3)在类前加载 fix-cm，会影响整书的字体缩放。样稿宜先比较统一方案与分册差异，在需要时仅调整特定标题。抽看 I.11 的实数空间、V.5 与 VI.6 的 Lᵖ、VII.6 及 VII.8 的标题，以及含公式的任务栏。

| 依赖来源 | 合卷处理 | 核验对象 |
|---|---|---|
| I 的 [latexmkrc](../Mathematical%20Analysis/latexmkrc) 和 [msbm10](../Mathematical%20Analysis/config/cmap/msbm10) | 从合卷工程根目录用相对路径把 config/cmap 加到 CMAPFONTS 搜索路径，保留系统默认及原有路径 | MSBM10 的 ⊊、⊋、⊈、宽帽号与字母提取 |
| 合卷 [latexmkrc](latexmkrc) 与 [CMSY8](config/cmap-book/cmsy8)、[CMEX8](config/cmap-book/cmex8) | 以 Analysis-and-Differential-Equations.tex 为入口时，优先查找 config/cmap-book。七份校样与阶段 2 样稿沿用原搜索路径 | 七部共同使用数学字体后，保证小字号撇号、积分号等符号的文字提取。CMSY8 按 TeX Live 的 texmsym.enc 与 glyphtounicode.tex 对应，CMEX8 覆盖 texmext.enc 的运算符和宽重音符号 |
| VI 的 [pdfglyphlist.txt](../Functional%20Analysis/pdfglyphlist.txt) | 根目录保留补充字形表，依靠发行版的 texglyphlist.txt 与 glyphlist.txt 处理其余字形 | arrowhookleft 对应 U+21AA，检查 CMMI10 数学斜体和钩箭头 |

两项补充分别涉及 CMap 和字形名。后续应在同一构建中复查 xdvipdfmx 的实际输出，同时比较字符复制和公式渲染。[测度与积分核查](../Measure%20and%20Integral/CHECKS.md#L31)另记有 CMMI10、CMSY10 和 CMEX10 的 ToUnicode 缺失，不能由字体已嵌入推断文本一定可复制。

## 各部设置的作用范围

| 部与入口 | 接入事项 | 恢复与检查 |
|---|---|---|
| [I 数学分析](../Mathematical%20Analysis/Mathematical-Analysis.tex) | 统一加载 mathrsfs、centernot。第 2 章起接入长页眉和节前留白。第 14 章人物卡上区行距 0.93 | 离部前清页，恢复节命令、页眉和卡片样式。第 14 章有一处原用 tcolorbox1 |
| [II 常微分方程](../Ordinary%20Differential%20Equations/Ordinary-Differential-Equations.tex) | 下区路线用 minipage 保持完整，保留九个一级补充书签 | 分部结束后撤销包裹。由本册取一次水印钩子 |
| [III 基础偏微分方程](../Basic%20Partial%20Differential%20Equations/Basic-Partial-Differential-Equations.tex) | [题记](../Basic%20Partial%20Differential%20Equations/config/bpde-briefing.tex)位于人物卡上区末尾，[导读配置](../Basic%20Partial%20Differential%20Equations/config/bpde-frontmatter.tex)只在导读启用。首章 10 次 `\BPDEChapterNumber` 用第二参数引用 | 保留第 7、8 章五个 `\BPDEDetailBookmark`。显式恢复书签深度，样稿缺章跳转单列 |
| [IV 高级复分析](../Advanced%20Complex%20Analysis/Advanced-Complex-Analysis.tex) | 提供第 7、15 章的 `\Log` 和第 11 章的 arrows.meta。[章配置](../Advanced%20Complex%20Analysis/config/aca-chapter.tex)改章标、题记与断页，[整册配置](../Advanced%20Complex%20Analysis/config/aca-volume.tex)调人物卡和定理题签 | 第 2 章起预留 11 行。核对第 7、13、14 章长卡、第 12 章练习 12.39。第 11–15 章题签限宽 137 mm。离部撤销钩子、节距和标题覆盖 |
| [V 测度与积分](../Measure%20and%20Integral/Measure-and-Integral.tex) | [题记与路线](../Measure%20and%20Integral/config/mi-layout.tex)仅本部应用。保留导读标题 Measure and Integration | 略去单页目录专用的 mi-contents。检查卡片和独立名言框均在 |
| [VI 泛函分析](../Functional%20Analysis/Functional-Analysis.tex) | 按本册启用深度 2，保留 16 项显式书签。第 11 章续篇从 11.3 接排 | 不重复章首和卡片，不重设章节计数。离部显式恢复书签深度 |
| [VII 调和分析](../Harmonic%20Analysis/Harmonic-Analysis.tex) | 合卷类后加载 [ha-notes](../Harmonic%20Analysis/config/ha-notes.sty) 和 [ha-study](../Harmonic%20Analysis/config/ha-study.sty)，关闭样例。九章中 57 个局部命令及定理禁止断页的设置保留原分组 | 核对 133 个单题书签、4 组综合题、314 处学习提示目标。每题退出后恢复深度。章内节选须带入所在分组及定义 |

## 公共依赖与证据范围

- 对照 09 模板，合卷类、装饰框和 11 个配置文件共 13 个文件逐字节一致。七册的装饰框文件均与合卷相同。七份水印配置也彼此一致。
- 保留 [ba-book](ba-book.cls#L19) 的宏包顺序，显式开启 parttoc。先 hyperref，后 cleveref。使用[分部目录](config/ba-parttoc.sty)与[分部导读](config/ba-archive.sty#L505)，不直接继承分册目录换页、局部条距或七份 Preface 目录项。题记只按原册显示规则接入。
- 从七个含解答入口追踪 7 篇导读、74 份一级正文和 67 份嵌套图源，排除注释后核对命令和环境。未发现正文要求外部题库、独立绘图脚本、文献数据库或额外系统字体。不同主题的装饰框编号沿用原调用。
- 逐册对照既有 build/full/*.fls。七册都记录了合卷模板直接声明的 27 个发行版宏包。所见发行版 .sty 文件共有 76 种，交集 73 种，余下三种为数分的 mathrsfs、centernot 和调和的 fix-cm。TikZ 库、类文件和项目内样式另计。既有记录不能代替新工程的独立复编，也不能完整反映驱动阶段的搜索路径。
- [CSV](inventory/dependencies.csv) 按工作区根目录记录 102 个来源文件的 158 项依赖与处置建议。行号从 1 起，范围含首尾。涉及汇总时列出入口区间或记录文件首行。source_sha256 为整个来源文件的字节摘要。旧 .fls 只作核查证据，后续重建时会改变，不应进入发行包。
