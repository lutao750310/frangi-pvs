# Frangi PVS 与 DTI-ALPS 实操手册

**[打开类淋巴系统影像实操首页](https://lutao750310.github.io/frangi-pvs/)**

两套手册共用 FSL 和 FSLeyes。首页可跳转到具体章节、在线练习和工具下载。程序包不含病例影像。

| 影像 | 在线手册 | 练习 | 本机工具 |
|---|---|---|---|
| 3D T1 与 FLAIR | [Frangi PVS](https://lutao750310.github.io/frangi-pvs/pvs.html) | [交互调参](https://lutao750310.github.io/frangi-pvs/tuning.html) · [逐簇复核](https://lutao750310.github.io/frangi-pvs/panel.html) | [PVS 脚本](https://lutao750310.github.io/frangi-pvs/PVS_Frangi.zip) |
| DWI 与梯度表 | [DTI-ALPS 单掩膜](https://lutao750310.github.io/frangi-pvs/alps/) | [放置四区](https://lutao750310.github.io/frangi-pvs/alps/place.html) · [方向复核](https://lutao750310.github.io/frangi-pvs/alps/qc.html) | [ALPS 面板](https://lutao750310.github.io/frangi-pvs/alps/ALPS_SingleMask.zip) |

## DTI-ALPS · 一张掩膜放置四个 ROI

**[附录 A · BET 七档阈值对照](https://lutao750310.github.io/frangi-pvs/alps/bet.html)**　先看额部，再看后缘。五处局部窗口各有三层，可切换轮廓、填充、差异和底图，支持放大投屏。

**[附录 B · 分四次新建掩膜](https://lutao750310.github.io/frangi-pvs/alps/four-masks.html)**　用 FSLeyes 原生画笔为每个 ROI 单独存一张图，四张图的前景值都为 1。已有四个文件可直接[下载四掩膜计算面板](https://lutao750310.github.io/frangi-pvs/alps/ALPS_Calculator.zip)，无需重画。

从[单壳 DWI 预处理](https://lutao750310.github.io/frangi-pvs/alps/prep.html)开始。已有 DTIFIT 输出时可直接[打开面板](https://lutao750310.github.io/frangi-pvs/alps/orient.html)，在普通浏览模式下依次放置左投射、左联合、右投射、右联合。画偏时可[只移动一个方块](https://lutao750310.github.io/frangi-pvs/alps/move.html#move-lab)，复核后保存一张标签图和一份 CSV。

[读表练习](https://lutao750310.github.io/frangi-pvs/alps/outputs.html#read-result)提供模拟 CSV，可在浏览器本地复算八个扩散系数对应的指数。操作截图是去标识的教学示例，模拟表数值与截图独立。网站和下载包不提供原始 MRI、病例掩膜或真实结果表。

## Frangi PVS · 从候选到分区统计

用 FSL 和 FSLeyes 从 T1 与 FLAIR 影像提取血管周围间隙候选，复核位置并导出分区统计。

**[在线阅读](https://lutao750310.github.io/frangi-pvs/pvs.html)** · [交互调参](https://lutao750310.github.io/frangi-pvs/tuning.html) · [白质复核与典型假阳性](https://lutao750310.github.io/frangi-pvs/appendix.html) · [准备输入](https://lutao750310.github.io/frangi-pvs/setup.html) · [下载脚本包](https://lutao750310.github.io/frangi-pvs/PVS_Frangi.zip)

### 2.2 版操作

同一窗口调参和逐簇复核。默认保留白质边界。复现内缩 1 mm 的旧结果时取消该选项。第 04 栏可成对保存自动与复核结果。续做从 Review.py 打开原目录，再点「继续调参并复核」。见[面板](chapters/panel.md)和[导出说明](chapters/outputs.md)。

### 附录 A · 白质复核练习

[打开三道读图题](https://lutao750310.github.io/frangi-pvs/appendix.html) 或[阅读章节源文](chapters/appendix.md)。重点对照 T1 和 FLAIR，辨认白质高信号边缘、腔隙误检和漏检。论文图片通过原文链接查看，需联网。附录末尾可下载空白复核疑点表，填写后只保存在本地。

### 附录 B · 五处候选追踪

[打开九层交互图](https://lutao750310.github.io/frangi-pvs/trace.html) 或[阅读章节源文](chapters/trace.md)。从 ③ 和 ⑤ 开始，切换 T1 / FLAIR、候选叠图及两档响应阈值。可自由点查、按方向键微调，或放大投屏、隐藏判读。

公开版只保留去标识的局部灰度图、筛选状态和五处示例的舍入响应。行、列、层号从局部图重新编号，不能用于定位原始影像。示例可离线运行，网页不读取个人病例。

### 附录 C · 方向与切面

[打开三切面演示](https://lutao750310.github.io/frangi-pvs/direction.html) 或[阅读章节源文](chapters/direction.md)。在基底节和两个白质例子中翻层，先只看轴位，再揭晓三切面。旋转圆管，观察左右走行和上下走行分别在哪个切面呈圆形。ALPS 使用侧脑室体部旁的局部方向假设。

## 本地阅读

下载本项目并解压，双击 `docs/index.html` 或 `docs/alps/index.html`。打开「阈值与体积筛选」可以比较九组参数的结果，浏览器无需安装 FSL。页面内可按 Ctrl K 或 ⌘ K 搜索文件名、命令和操作步骤。

[预处理配图](https://lutao750310.github.io/frangi-pvs/segmentation.html)、[配准设置](https://lutao750310.github.io/frangi-pvs/registration.html)和[逐簇复核三视图](https://lutao750310.github.io/frangi-pvs/panel.html)可点开放大。操作截图使用去标识的教学示例，交互调参使用独立的三维合成体。网页不会接收或上传影像。教程里的 Sub01 是示例目录名。使用自己的数据时，解压 `docs/PVS_Frangi.zip`，在单独的本地工作目录运行。请勿提交受试者资料、未经脱敏的截图或病例结果目录。

## 网站部署

### GitHub Pages

本项目从 `main` 分支下的 `docs/` 目录发布。若要发布自己的副本，请按以下步骤操作。

1. 创建名为 `frangi-pvs` 的项目仓库，将解压后的项目内容放到 main 分支。仓库根目录应直接看到 `README.md`、`docs/` 等文件和目录，保留 `docs/.nojekyll`。
2. 在仓库 **Settings → Pages** 中选择 **Deploy from a branch**，分支选 **main**，目录选 **/docs**，保存。
3. 发布完成后，从 Pages 设置页打开实际网址。使用默认域名时通常为 `https://用户名.github.io/frangi-pvs/`。个人主页可以直接链接该地址或其中某一章，例如 `tuning.html`。

具体配置见 [GitHub Pages 官方指南](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)。

### 已有个人网站

把 `docs/` 内的所有文件原样放进网站的一个独立子目录，如 `/frangi-pvs/`。保留 `assets/` 和脚本压缩包。所有站内地址都使用相对路径。

## 修改文档

总入口位于 `theme/home.html`，构建后发布到 `docs/index.html`。PVS 概览由 `chapters/index.md` 生成到 `docs/pvs.html`，ALPS 概览保留在 `docs/alps/index.html`。首页只引用已审核过的公开配图。

正文位于 `chapters/`，页面样式、导航模板和脚本位于 `theme/`，计算程序位于 `software/PVS_Frangi/`。新增章节时同步更新 `build.py` 中的章节顺序。保留正文里的 `<!-- experiment -->` 和 `<!-- review-sheet -->`，生成页面时会在这里插入配图、交互演示和空白记录表。

附录 B 使用 `theme/trace.js`、`theme/trace.css` 和审核过的局部图与筛选状态。构建时检查图片与状态文件的 SHA-256、数据字段和网格尺寸。保留章节里的 `<!-- trace-view -->`、`<!-- trace-overview -->` 和 `<!-- trace-pairs -->`，不要复制含原始数据的本地交互页。

附录 C 使用 `theme/direction.js`、`theme/direction.css` 与 `theme/direction-cells.json`。三组数据只含局部相对偏移，构建时校验摘要、范围和体素数。请勿加入原始坐标、病例编号或图像。

ALPS 章节在 `chapters/alps/`，配套样式与练习在 `theme/alps/` 和 `alps_public.py`，两个面板分别在 `software/ALPS_SingleMask/` 和 `software/ALPS_Calculator/`。两个下载包共用前者的 `alps.py`。读表练习只使用构建时生成的虚构数据。不要以课堂版 HTML 或含病例结果的压缩包替换公开版。

ALPS 附录 A 使用独立的 `theme/alps/bet.js`、`bet.css` 和经审核的 `bet-samples.json`。构建时核对摘要、灰度级、局部尺寸、切片数量和七档掩膜值。仅使用局部相对层号，禁止加入原始影像、绝对坐标或本地讲者页。

截图源文件位于 `theme/steps/` 和 `theme/alps/steps/`。只使用逐张核对过的公开版 PNG。请先在仓库外移除身份信息、原始编号、路径和图片元数据，排查面部特征，再将审核后的文件名和 SHA-256 写入对应文件夹的 `checked.sha256`。构建时按清单核对并复制。论文图使用原文链接。

使用 Python 3.10 或以上版本，在项目根目录执行以下命令。

```bash
python -m pip install -r requirements.txt
python build.py
```

构建会更新 `docs/` 中的网页、搜索索引和脚本包。检查本地预览后，将改动和生成的 `docs/` 一起提交。只修改文字时不必重新计算演示图。

如需重算合成示例，先在有 NumPy、SciPy、NiBabel 和 Pillow 的环境中运行 `python phantom.py`，再执行 `python build.py`。合成示例只演示管状响应、连通和体积筛选，未模拟真实解剖结构和 FLAIR 筛选。自动输出须人工复核。
