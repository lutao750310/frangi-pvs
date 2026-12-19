# FSLeyes 四掩膜 ALPS 计算面板

[附录 B · 四次新建与保存](https://lutao750310.github.io/frangi-pvs/alps/four-masks.html)　[单掩膜方法](https://lutao750310.github.io/frangi-pvs/alps/place.html)

解压后将 `ALPS_Calculator.py` 与 `alps.py` 留在同一个文件夹。该包只含程序和说明，影像与结果保留在本机。

1. 加载同一病例同一次 DTIFIT 的 `dti_tensor`、`dti_FA` 和 `dti_V1`。核对图像轴顺序为左右、前后、上下，头位和图像方向适合本课计算。只使用 DTIFIT 输出的六卷张量。
2. 每次选中三维 FA，用 Tools → Edit mode 的新建掩膜工具创建空白三维图。用 2D 铅笔，Selection size 3，Fill value 1，在轴位图点一次。四次分别保存 `roi_L_proj.nii.gz`、`roi_L_assoc.nii.gz`、`roi_R_proj.nii.gz`、`roi_R_assoc.nii.gz`。已有四张图可直接使用。
3. 退出编辑，点 File → Run script，选 `ALPS_Calculator.py`。选择张量和四个独立 ROI。FA 和 V1 用于辅助核查，课堂请一并选择。点「检查输入」和各行「定位」。本课要求同层、每区完整 3×3、四区不重叠，需人工查看左右、位置及形状。
4. 点「确认并计算」，填写脱敏编号，点「导出 CSV」。面板读取当前图层，改过掩膜时先保存再复算。核对表格中的图层名，避免泄露身份信息。
5. 单侧 ALPS =（投射区 Dxx + 联合区 Dxx）÷（投射区 Dyy + 联合区 Dzz），各项取 ROI 内均值。双侧为左右指数的算术平均。结果供教学与研究使用。

若手里只有一张带 1–4 标签的图，请用单掩膜面板。两个版本共用计算模块。
