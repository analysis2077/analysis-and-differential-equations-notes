# 合卷素材核对

本版需要 **152 张图片与 67 份外部 TikZ 源文件**。共 219 个目标路径，源文件齐全，219 个 SHA-256 均不同。静态盘点以[七册正式入口](../../Book合卷计划.md)为准，已核对各册现有的整册编译记录。合卷排版后仍须检查图片实际落点，本表不代表 PDF 已验收。

## 清单

- [素材总表](inventory/assets.csv) 每个目标文件一行。source 从[工作区根目录](../../)起算，target 从[合卷工程](./)起算，均保留原大小写。sha256 为小写十六进制，bytes 为原文件字节数，像素尺寸只用于图片。空部号表示全书通用，多个部号、课程码或章号用竖线分隔。
- [章首页对照表](inventory/asset-openings.csv) 按正文顺序列出 73 个章首，含源文件、续篇、横幅、人物图与外部图形输入数。章号 C 仅供清单识别综合习题。正文内直接绘制的 TikZ 图随章节保存。
- [来源比对表](inventory/asset-comparisons.csv) 收录 174 次哈希比对。按 target 对照总表，alternative 仅供复核，不重复汇入。比对范围包括七册封面、校徽、水印，以及[合卷模板](../../BlueArchiveMathTemplate/book/09-All-in-One/)和[旧总书](../../Analysis%20and%20Differential%20Equations%20All/)中与目标同路径的图片。路径比对忽略大小写，清单保留磁盘实际拼写。

## 分部核对

| 部 | 分册素材记录 | 扉页主题 | 横幅 | 人物图落点 | 不同人物图 | 外部图形源码 |
|---|---|---|---:|---:|---:|---:|
| I | [数学分析](../Mathematical%20Analysis/ASSETS.md) | Millennium | 15 | 15 | 15 | 0 |
| II | [常微分方程](../Ordinary%20Differential%20Equations/ASSETS.md) | Shanhaijing | 7 | 7 | 7 | 0 |
| III | [基础偏微分方程](../Basic%20Partial%20Differential%20Equations/ASSETS.md) | Gehenna | 9 | 9 | 9 | 0 |
| IV | [高级复分析](../Advanced%20Complex%20Analysis/ASSETS.md) | Trinity | 15 | 15 | 15 | 0 |
| V | [测度与积分](../Measure%20and%20Integral/ASSETS.md) | Abydos | 6 | 6 | 6 | 0 |
| VI | [泛函分析](../Functional%20Analysis/ASSETS.md) | Hyakkiyako | 11 | 10 | 10 | 0 |
| VII | [调和分析](../Harmonic%20Analysis/ASSETS.md) | Serika P1 | 10 | 9 | 1 | 67 |
| 合计 | | | **73** | **71** | **63** | **67** |

另计 1 张[夏莱封面](../../BlueArchiveMathTemplate/book/09-All-in-One/assets/cg/cover/cover-main.jpg)、7 张扉页、7 枚主色校徽和 1 张水印。夏莱用于总序，Part V 与 VII 共用阿拜多斯校徽。七张分部扉页均与对应分册的封面哈希相同，采用合卷模板的扉页路径。七册的独立封面无需另外带入。

## 图片取舍与后续抽查

1. **同路径异图。** 旧总书中有 140 张与本版同路径的图，137 张字节一致。另 3 张采用模板新图，分别是[千年](../../BlueArchiveMathTemplate/book/09-All-in-One/assets/cg/millennium/part/millennium-part-default.jpg)、[格黑娜](../../BlueArchiveMathTemplate/book/09-All-in-One/assets/cg/gehenna/part/gehenna-part-default.jpg)、[圣三一](../../BlueArchiveMathTemplate/book/09-All-in-One/assets/cg/trinity/part/trinity-part-default.jpg)。七册素材与合卷模板中同路径的 13 张章图或头像全部同哈希。模板 mika.png 与分册 Mika.png 内容一致，目标文件名沿用高级复分析正文的 Mika.png。
2. **章图按原文指定。** 测度与积分第 4 章引用 M-ch6.jpg，第 6 章引用 M-ch4.jpg。泛函分析第 11 章无独立人物卡，续篇沿用本章。调和分析九章共用 serika-smile.png，综合题无人物卡。
3. **调和分析综合题单独检验。** [第 10 张横幅](../Harmonic%20Analysis/assets/cg/serika/chapter/serika-chapter-10.jpg)是 JPEG，前九张是 PNG。[分册章首](../Harmonic%20Analysis/config/ba-chapters.sty#L95)为带图的无编号章写入目录并绘图。[合卷章首](../../BlueArchiveMathTemplate/book/09-All-in-One/config/ba-chapters.sty#L349)的星号分支忽略图片参数。样稿需检查第 10 张图、标题、目录、书签及链接。
4. **防止默认图掩盖缺图。** [模板绘图逻辑](../../BlueArchiveMathTemplate/book/09-All-in-One/config/ba-assets.sty#L141)允许使用默认章图或矢量占位。其余六部的备用横幅均未列为正文章图。[芹香默认横幅](../../BlueArchiveMathTemplate/book/09-All-in-One/config/ba-themes.sty#L335)恰为第一张。应逐章比对实际横幅和人物图，尤其核查第 2–9 章是否误用了第 1 张。既有分册文件读取记录无法证明合卷中的绘制位置及裁切效果。
5. **全书共用水印。** [ODE 原图](../../Ordinary%20Differential%20Equations/assets/watermark/watermark_1.png)与七册副本逐字节相同，七份[水印配置](../Ordinary%20Differential%20Equations/config/ode-watermark.tex)也一致。合卷只加载一次，物理第 1 页不加水印，其余页居中下移 22 mm，宽度为纸宽的 70%，不透明度 0.09。样稿需核查整页背景与水印的叠放顺序。

## 静态复核

在合卷工程根目录运行[盘点脚本](tools/audit-assets.mjs)。只使用 Node.js 标准库，不调用 TeX，不复制图片。

| 命令 | 作用 |
|---|---|
| `node tools/audit-assets.mjs` | 从分册入口重新推导所需素材，核对源文件、路径大小写、哈希与三份清单。若有 build/full 下的整册 .fls，同时核对章节顺序和外部素材集合。输出中的 recorderChecks 列出参与交叉检查的课程。 |
| `node tools/audit-assets.mjs --check-targets` | 在上述检查之外，校验合卷工程内全部 219 个目标文件的大小写和哈希。适用于完整汇集后。 |
| `node tools/audit-assets.mjs --write` | 重建上述三份 CSV。脚本按本版七册数量和章首页例外进行检查。续写章节或引入新图形命令时先核对脚本的识别规则和基准数量。 |

图像的使用说明见[素材声明](ASSETS_NOTICE.md)。模板代码的许可不涵盖角色、校徽和插画。
