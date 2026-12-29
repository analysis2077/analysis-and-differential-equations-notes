# 七部正文清单

[合卷计划](../../Book合卷计划.md) · [分册入口](inventory/volumes.csv) · [正文输入顺序](inventory/inputs.csv) · [章目录](inventory/chapters.csv) · [节目录](inventory/sections.csv)

本版采用七个已验收的含解答整册入口。**共 72 个编号章、416 个编号节，另有调和分析无编号综合习题。** 下表链接直达各册首个正文输入。页数沿用原分册，合卷页码待排版后核定。

| 部 | 分册入口 | 一级正文文件 | 编号章 | 编号节 | 分册正文页数 |
|---|---|---:|---:|---:|---:|
| I | [数学分析](../Mathematical%20Analysis/Mathematical-Analysis.tex#L47) | 15 | 15 | 66 | 1,167 |
| II | [常微分方程](../Ordinary%20Differential%20Equations/Ordinary-Differential-Equations.tex#L36) | 7 | 7 | 30 | 366 |
| III | [基础偏微分方程](../Basic%20Partial%20Differential%20Equations/Basic-Partial-Differential-Equations.tex#L35) | 9 | 9 | 50 | 287 |
| IV | [高级复分析](../Advanced%20Complex%20Analysis/Advanced-Complex-Analysis.tex#L36) | 15 | 15 | 92 | 721 |
| V | [测度与积分](../Measure%20and%20Integral/Measure-and-Integral.tex#L33) | 6 | 6 | 38 | 299 |
| VI | [泛函分析](../Functional%20Analysis/Functional-Analysis.tex#L45) | 12 | 11 | 73 | 755 |
| VII | [调和分析](../Harmonic%20Analysis/Harmonic-Analysis.tex#L62) | 10 | 9 | 67 | 448 |
| **合计** | | **74** | **72** | **416** | **4,043** |

## 文件与章节的对应关系

- 数分[第 6 章](../Mathematical%20Analysis/chapters/millennium/chapter01-basic-analysis-6.tex#L5781)最后两节依次为 *Some Applications of Integration* 和 *Improper Integrals*，各出现一次。基础偏微第 1、9 章均用 `-final` 文件。复分析只取高级卷 15 章。
- 泛函[第 11 章主篇与续篇](../Functional%20Analysis/Functional-Analysis.tex#L57)分别为第 63、64 份输入。主篇从印刷页 506 开始，第 11.3 节从续篇首行、印刷页 629 接排，第 11.4 节始于印刷页 688。两份输入合计四节。
- 调和[综合习题](../Harmonic%20Analysis/chapters/serika/10-comprehensive-exercises.tex#L6)为第 74 份输入，印刷页 427 起单列 *Comprehensive Exercises*，章号留空。第十张横幅只表示素材序号。综合题共 38 道，分组始于 C.1、C.10、C.20、C.31。前九章另有 95 道题，第 7、9 章未设独立习题。全册 133 道题与其解答按题号、顺序逐一配对。

## 数学环境基线

[逐文件统计](inventory/environments.csv)按 74 份一级输入分别记录，泛函续篇与主体共用章号。下表统计含解答版源文件中实际写出的环境，供排版后逐章对照。题目可能含多个小问，解答也可能拆开排，环境个数与题数不能直接等同。调和分析的 133 道题另按题号核验。

| 部 | theorem | proof | proofidea | exercise | HAexercise | problem | solution |
|---|---:|---:|---:|---:|---:|---:|---:|
| I | 264 | 657 | 2 | 99 | 0 | 25 | 134 |
| II | 145 | 194 | 136 | 133 | 0 | 0 | 0 |
| III | 80 | 119 | 0 | 8 | 0 | 0 | 0 |
| IV | 119 | 338 | 100 | 209 | 0 | 0 | 115 |
| V | 74 | 188 | 14 | 89 | 0 | 0 | 0 |
| VI | 88 | 197 | 99 | 174 | 0 | 45 | 112 |
| VII | 96 | 173 | 0 | 0 | 133 | 0 | 133 |
| **合计** | **866** | **1,866** | **351** | **712** | **133** | **70** | **494** |

计数前剔除注释并展开调和分析外部图形输入，按嵌套次序核对所有环境起止。各册的 figure、手工递增图号、HAvisual 和 tikzpicture 分列，其中一幅图可同时包含多种环境，不宜相加。未执行 TeX 宏展开。

## 核对方法

[盘点脚本](tools/audit-content.mjs)按正式入口正文区的 `chapters/` 输入顺序读取，核对各册已有 `build/full/*.fls` 的首次打开顺序。章、节逐项对照同名 `.toc` 的层级、编号、标题和目标，保留数学记号，优先使用目录短标题与印刷文本。编号节统计止于 `section`，不含无编号补充材料及更深层标题。前言、配置和嵌套图形输入另计。

表中路径均相对[工作区根目录](../../)。`input_id` 按全书输入顺序从 1 起算。`source_line`、`toc_line` 分别指向源文件与原分册目录行。`printed_page` 是原分册目录所列起始页，续篇取首节页码。`toc_target` 是分册内目标，须结合 `course` 区分。节号按文本读取，保留小数点后的零。入口、目录及 74 份正文均按原始字节记录 SHA-256。分册验收记录的正文与前置页数之和已和各册 `.aux` 的总页数核对，七册合计 4,082 页。

在合订工程目录执行下列命令。使用其他工作目录时可将脚本路径换成绝对路径。仅需 Node.js 标准库和原分册已有构建记录，不调用 TeX。

```powershell
node tools/audit-content.mjs --check
```

省略参数同样只读。分册定稿更新后，先确认新的收录范围、页数和验收记录，按需调整脚本中的预期数量，再用 `--write` 重建上述五表。
