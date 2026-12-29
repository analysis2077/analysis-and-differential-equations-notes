# 分析与微分方程笔记

*The Unfinished Way* · Analysis2077 · Schale Mathematical Archive

![七册合影](docs/banner.jpg)

《分析与微分方程》数学笔记（**The Unfinished Way**）的 XeLaTeX 源码。共七部，七部独立成书合计 4,080 页；合订工程约 4,102 页。笔记仍在续写中。

> **仓库说明**：本仓库目前**只发布 LaTeX 源码与静态素材，不包含 PDF，也不包含 `output/`、`build/` 下的构建产物**。合订工程 README 中指向 `output/` 和原工作区路径的链接，需要在本地编译或回到原工作区后才有效。完整编译耗时很长。

## 目录

- [七部合订工程](#七部合订工程)
- [七部独立教材](#七部独立教材)
- [构建](#构建)
- [许可与素材](#许可与素材)
- [相关仓库](#相关仓库)

## 七部合订工程

[`Analysis and Differential Equations/`](Analysis%20and%20Differential%20Equations/) 是七部合订工程：总封面、总序、总目录、七部正文与综合习题由[入口文件](Analysis%20and%20Differential%20Equations/Analysis-and-Differential-Equations.tex)装配。

- [构建与核验说明](Analysis%20and%20Differential%20Equations/README.md)
- [逐页核验记录](Analysis%20and%20Differential%20Equations/CHECKS.md)
- [正文清单](Analysis%20and%20Differential%20Equations/INVENTORY.md)

## 七部独立教材

| 部 | 课程 | 页数 | 源码入口 |
|---|---|---:|---|
| I | [Mathematical Analysis / 数学分析](Mathematical%20Analysis/) | 1,173 | [Mathematical-Analysis.tex](Mathematical%20Analysis/Mathematical-Analysis.tex) |
| II | [Ordinary Differential Equations / 常微分方程](Ordinary%20Differential%20Equations/) | 370 | [Ordinary-Differential-Equations.tex](Ordinary%20Differential%20Equations/Ordinary-Differential-Equations.tex) |
| III | [Basic Partial Differential Equations / 基础偏微分方程](Basic%20Partial%20Differential%20Equations/) | 292 | [Basic-Partial-Differential-Equations.tex](Basic%20Partial%20Differential%20Equations/Basic-Partial-Differential-Equations.tex) |
| IV | [Advanced Complex Analysis / 高级复分析](Advanced%20Complex%20Analysis/) | 726 | [Advanced-Complex-Analysis.tex](Advanced%20Complex%20Analysis/Advanced-Complex-Analysis.tex) |
| V | [Measure and Integral / 测度与积分](Measure%20and%20Integral/) | 304 | [Measure-and-Integral.tex](Measure%20and%20Integral/Measure-and-Integral.tex) |
| VI | [Functional Analysis / 泛函分析](Functional%20Analysis/) | 762 | [Functional-Analysis.tex](Functional%20Analysis/Functional-Analysis.tex) |
| VII | [Harmonic Analysis / 调和分析](Harmonic%20Analysis/) | 453 | [Harmonic-Analysis.tex](Harmonic%20Analysis/Harmonic-Analysis.tex) |

页数为对应独立成书 PDF 的页数。七部合计 4,080 页；合订版另含总序、总目录等前置内容，共约 4,102 页。

## 构建

需要 TeX Live 2026（XeLaTeX 与 latexmk）。在每本书的目录中编译各自的入口文件；合订工程从 [`Analysis and Differential Equations/Analysis-and-Differential-Equations.tex`](Analysis%20and%20Differential%20Equations/Analysis-and-Differential-Equations.tex) 编译，完整命令、素材与依赖说明见该目录的 [README](Analysis%20and%20Differential%20Equations/README.md) 与 [DEPENDENCIES.md](Analysis%20and%20Differential%20Equations/DEPENDENCIES.md)。

合订版约 4,102 页，完整编译耗时很长。仓库中另有 Node.js / Python 的静态核验脚本，依赖见合订工程 README。

## 许可与素材

本仓库采用分层许可：

- **笔记正文**（文字、公式、题解等）：[CC BY-NC-SA 4.0](LICENSE)（署名—非商业性使用—相同方式共享 4.0）。
- **LaTeX 模板与构建代码**（`.cls`、`.sty`、模板配置、脚本与模板文档）：[MIT](LICENSE-CODE)。
- **图片素材**：不适用上述许可。Blue Archive 相关图片的版权归 Nexon Games / Yostar / NAT Games 等权利方所有；本仓库为个人非商业同人作品，与权利方无关联，素材仅限个人学习与排版使用，详见 [ASSETS_NOTICE.md](Analysis%20and%20Differential%20Equations/ASSETS_NOTICE.md) 与 [SERIKA_ASSETS.md](Analysis%20and%20Differential%20Equations/SERIKA_ASSETS.md)。

各分册目录下原有的 `LICENSE` 文件覆盖范围以其中的 Scope note 为准；笔记正文的统一许可以本 README 与根目录 [LICENSE](LICENSE) 为准。

## 相关仓库

- [blue-archive-math-book](https://github.com/analysis2077/blue-archive-math-book)：带素材的 Blue Archive 风格模板
- [blue-archive-math-book-asset-free](https://github.com/analysis2077/blue-archive-math-book-asset-free)：无素材的模板版本
