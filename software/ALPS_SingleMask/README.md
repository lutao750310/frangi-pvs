# DTI-ALPS 单掩膜面板

[在线手册](https://lutao750310.github.io/frangi-pvs/alps/) · [放置四区](https://lutao750310.github.io/frangi-pvs/alps/place.html) · [方向复核](https://lutao750310.github.io/frangi-pvs/alps/qc.html)

本工具在本机 FSLeyes 内运行，用于软件教学。工具包不含 MRI、病例掩膜或结果表。请将两个 Python 文件放在一起，另备已经授权使用的影像。

1. 准备同次 DTIFIT 的 `dti_tensor.nii.gz`、`dti_FA.nii.gz`、`dti_V1.nii.gz`。勾选张量输出或使用 `--save_tensor`。本课检查的图像轴顺序为 X 左右、Y 前后、Z 上下，使用前需核对方向和头位。
2. 已在 FSLeyes 中打开 FA 和 V1 时，点 **File → Run script**，选 `ALPS_SingleMask.py`。在面板中选择张量、FA 和 V1。Linux 也可以解压后从上层目录运行下方命令，将示例目录换成本机路径。
3. 保持普通浏览模式。点「新建空白掩膜」一次，或载入已有的 `roi_ALPS.nii.gz`。按图上的 L/R 标记定位。每次在轴位图上选中心，点对应一行的「放在十字线」。标签依次为 1 左投射、2 左联合、3 右投射、4 右联合，背景 0。
4. 点「检查输入」。本课每个 ROI 为单层 3×3，投射区检查 Z 方向，联合区检查 Y 方向。看邻层时可暂时隐藏掩膜。要修改一个方块，选好新中心，再点该行「移至十字线」。面板可撤销一次移动。
5. 复核后点「保存掩膜」，再「确认并计算」。填写脱敏编号并「导出 CSV」。移动后请重新保存、计算、另存结果。每次访视只统计最终确认的一版。

```bash
bash ALPS_SingleMask/launch.sh subjects/Demo-A/work_fsl
```

方向提示辅助定位。请勿将演示坐标直接套用到其他影像，也不要把示例指数当作诊断阈值。
