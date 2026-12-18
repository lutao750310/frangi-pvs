# Frangi PVS 操作手册

用 FSL 和 FSLeyes 从 T1 与 FLAIR 影像提取血管周围间隙候选，复核位置并导出分区统计。适用于软件实操和方法演示。

**[在线阅读](https://lutao750310.github.io/frangi-pvs/)** · [交互调参](https://lutao750310.github.io/frangi-pvs/tuning.html) · [白质复核与典型假阳性](https://lutao750310.github.io/frangi-pvs/appendix.html) · [准备输入](https://lutao750310.github.io/frangi-pvs/setup.html) · [下载脚本包](https://lutao750310.github.io/frangi-pvs/PVS_Frangi.zip)

## 2.2 版操作

同一窗口调参和逐簇复核。默认保留白质边界。复现内缩 1 mm 的旧结果时取消该选项。第 04 栏可成对保存自动与复核结果。续做从 Review.py 打开原目录，再点「继续调参并复核」。见[面板](chapters/panel.md)和[导出说明](chapters/outputs.md)。

## 附录 A · 白质复核练习

[打开三道读图题](https://lutao750310.github.io/frangi-pvs/appendix.html) 或[阅读章节源文](chapters/appendix.md)。重点对照 T1 和 FLAIR，辨认白质高信号边缘、腔隙误检和漏检。论文图片通过原文链接查看，需联网。附录末尾可下载空白复核疑点表，填写后只保存在本地。

## 本地阅读

下载本项目并解压，双击 `docs/index.html`。打开「阈值与体积筛选」可以比较九组参数的结果，浏览器无需安装 FSL。页面内可按 Ctrl K 或 ⌘ K 搜索文件名、命令和操作步骤。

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

正文位于 `chapters/`，页面样式、导航模板和脚本位于 `theme/`，计算程序位于 `software/PVS_Frangi/`。新增章节时同步更新 `build.py` 中的章节顺序。保留正文里的 `<!-- experiment -->` 和 `<!-- review-sheet -->`，生成页面时会在这里插入配图、交互演示和空白记录表。

截图源文件位于 `theme/steps/`。只使用逐张核对过的公开版 PNG。请先在仓库外移除身份信息、原始编号、路径和图片元数据，排查面部特征，再将审核后的文件名和 SHA-256 写入 `theme/steps/checked.sha256`。构建时按清单核对并复制。论文图使用原文链接。

使用 Python 3.10 或以上版本，在项目根目录执行以下命令。

```bash
python -m pip install -r requirements.txt
python build.py
```

构建会更新 `docs/` 中的网页、搜索索引和脚本包。检查本地预览后，将改动和生成的 `docs/` 一起提交。只修改文字时不必重新计算演示图。

如需重算合成示例，先在有 NumPy、SciPy、NiBabel 和 Pillow 的环境中运行 `python phantom.py`，再执行 `python build.py`。合成示例只演示管状响应、连通和体积筛选，未模拟真实解剖结构和 FLAIR 筛选。自动输出须人工复核。
