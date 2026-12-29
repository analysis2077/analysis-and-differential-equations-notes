# 合卷标签与跳转核查

[合卷计划](../../Book合卷计划.md) · [完整标签表](inventory/labels.csv) · [逐处改名记录](inventory/reference-changes.csv) · [核查脚本](tools/audit-references.mjs)

阶段 1 核对七个含解答整册的既有记录。**7,001 个标签均能定位到源文件，分册内部没有重名。** 其中 26 个原键分别出现在两册。

阶段 3 已按下表在合卷生成副本中区分 52 个定义并调整 17 处引用。七份局部校样的辅助文件经[汇总查重](tools/check-stage3.py)，7,001 个正文标签和 7 个分部标签全部互异。七册定稿保持原样。阶段 4 在同一 PDF 内检查了 7,008 个标签及其配对记录、15,356 个命名目标与 5,620 个内部链接。各部正文标签相对本部正文起点的页码均未变动。见[验收记录](CHECKS.md)。

## 逐册基线

| 部 | 课程 | 标签定义 | 引用键出现次数 | 已区分的定义 | 已同步的引用 |
|---|---|---:|---:|---:|---:|
| I | MA 数学分析 | 2,332 | 446 | 18 | 4 |
| II | ODE 常微分方程 | 920 | 556 | 3 | 1 |
| III | BPDE 基础偏微分方程 | 682 | 315 | 1 | 1 |
| IV | ACA 高级复分析 | 1,240 | 531 | 11 | 4 |
| V | MI 测度与积分 | 498 | 248 | 12 | 2 |
| VI | FA 泛函分析 | 703 | 373 | 7 | 5 |
| VII | HA 调和分析 | 626 | 1,177 | 0 | 0 |
| **合计** | **七册** | **7,001** | **3,646** | **52** | **17** |

按七册正式入口同名的 `build/full/*.fls` 确认实际加载的导读、74 份一级正文、嵌套图形和配置。用对应的 `.aux` 核对标签、编号、分册印刷页与跳转目标。`cleveref` 自动生成的 `@cref` 辅助键逐条检查配对，不重复计数。样章、无解答版、旧编译副本和合订工程不参与。

其中 6,984 个定义位于 73 份正文。泛函分析第 11 章续篇已纳入检查，未单独定义标签。另外 17 个定义位于调和分析的 17 份图形源码中，汇集正文时须一起保留。

引用按源码中每次出现的键计数。多键 `\cref` 分项计算，含 `\ref`、`\Cref`、`\eqref`、`\hyperref` 及 [BPDE 的章号命令](../Basic%20Partial%20Differential%20Equations/Basic-Partial-Differential-Equations.tex#L17)的 10 处调用。共 3,646 次，均在所属分册找到定义。手写的数学编号、排版时宏展开的次数和 PDF 链接数量另行核对。脚本识别当前七册的写法，后续新增生成标签或间接引用的命令时须补充识别规则。

## 读取清单与处理重名

两表的 `source` 均从工作区根目录起算，`source_line` 从 1 开始。请将编号列作为文本读取，以保留 1.10、C.10 和手工公式标记等原始写法。

- [labels.csv](inventory/labels.csv) 按 Part 和分册辅助文件顺序排列。以 `course` 与 `source_key` 联合定位一个定义。`merged_key` 是合卷采用的键。`number`、`printed_page`、`source_anchor` 和 `aux_line` 记录分册原值及对应辅助文件行号。无编号综合题保留标题文字。133 个自动生成的题目标签定位到各自的 `HAexercise` 调用行。
- [reference-changes.csv](inventory/reference-changes.csv) 按原键分组，每个定义或引用各占一行。`kind` 区分 `definition` 和 `reference`，`command` 记录命令。若同一键两侧都没有被引用，两个定义仍须各自改名。

合卷汇集时只处理有冲突的 26 组。在原类型之后插入小写课程码，保留另外 6,949 个定义的原键。按课程和原键核对行内参数后再生成副本，避免全局替换同名字符串。原有 6,975 种键按此方案展开后得到 7,001 个互异键。合卷专有标签须另行查重。

| 原键 | 两个定义的合卷键 | 核对重点 |
|---|---|---|
| `thm:open-mapping` | `thm:aca:open-mapping`、`thm:fa:open-mapping` | [高级复分析第 5 章](../Advanced%20Complex%20Analysis/chapters/trinity/chapter04-Advanced-complex-5.tex#L579)与[泛函分析第 4 章](../Functional%20Analysis/chapters/hyakkiyako/chapter06-Functional-4.tex#L738)论述不同的开映射定理。两处证明应各自回到本部定理 |
| `eq:perron-envelope` | `eq:bpde:perron-envelope`、`eq:aca:perron-envelope` | [基础 PDE 第 5 章](../Basic%20Partial%20Differential%20Equations/chapters/gehenna/chapter03-basic-pde-5.tex#L1986)与[高级复分析第 7 章](../Advanced%20Complex%20Analysis/chapters/trinity/chapter04-Advanced-complex-7.tex#L4469)各有一处引用 |
| `ch:integration` | `ch:ma:integration`、`ch:mi:integration` | [测度与积分第 3 章](../Measure%20and%20Integral/chapters/abydos/chapter05-Measure-3.tex#L33)的两处引用均应回到本部第 2 章 |

## 编译阶段要核验的跳转

各册既有 `.aux` 中，1,037 个目标名在至少两册出现，例如七册都有 `chapter.1`。这是对分册独立命名的统计，合卷实际目标须等排版后检查。合卷模板已给[章与节](config/ba-chapters.sty#L53)和[定理类](config/ba-theorems.sty#L31)的目标加入部号。逐部从第 1 章重新编号时，另核对公式、图表、手工标记 `AMS.*`、无编号标题和书签的实际目标。

1. 核对已改名的 52 个定义和 17 处引用，检查文字编号和落点所在部、章与条目。多键引用逐键验证。以合卷新页码复核，分册印刷页只用于回查原稿。
2. 分册已有的 `.out` 记录中，另有 ODE 补充材料 9 项、BPDE 细目 5 项、FA 额外书签 16 项、HA 单题 133 项及综合题分组 4 项。核查层级与落点。分册封面和目录的 `course.cover.0` 与 `course.contents.0` 不随正文接入。
3. Part VII 独有的 141 个 `fa:` 标签包括 133 个题号、7 个习题节别名和 `fa:comprehensive`。[单题与分组书签](../Harmonic%20Analysis/config/ha-notes.sty#L61)沿用 `fa.problem.*` 与 `fa.group.*`。保留原键，按来源归入 HA。另查[学习提示锚点](../Harmonic%20Analysis/config/ha-study.sty#L7)的 `study.*` 序号。
4. Part VII 有八对标签共用落点，七对指向各自的习题节，另一对指向[无编号综合习题](../Harmonic%20Analysis/chapters/serika/10-comprehensive-exercises.tex#L7)。应保留两个标签指向同一目标的关系，并检查 PDF 中该目标只定义一次。

## 复核方式

保留七册的定稿源文件及相应整册辅助文件。在合订工程目录用 Node.js 运行以下命令，只读核对两张表。

```text
node tools/audit-references.mjs --check
```

分册今后修订并完成整册验收后，用 `node tools/audit-references.mjs --write` 更新两表，再复核变动。脚本不调用 TeX，不更新分册辅助文件。若源文件与上次排版记录不一致，先核实来源和版本，再采用新数据。
