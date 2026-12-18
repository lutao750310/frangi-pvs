# 准备单壳 DWI 和脑掩膜

这一步要得到 `nodif_brain_mask.nii.gz`。它圈定预处理的脑内范围。后面手工标记的四区掩膜另存为 `roi_ALPS.nii.gz`，两张图用途不同。

## 打开正确的目录

先解压[单掩膜工具包](../../docs/alps/ALPS_SingleMask.zip)，让 `ALPS_SingleMask` 与 `subjects` 同级。工具包只含脚本和说明，请自备有使用授权的影像。以下命令从培训根目录执行，示例为 Linux 上已配置好的 FSL 与 FSLeyes。

```text
培训根目录/
├── ALPS_SingleMask/
│   ├── ALPS_SingleMask.py
│   ├── alps.py
│   └── launch.sh
└── subjects/Demo-A/
    ├── dwi_alps/
    │   ├── dwi_b1000.nii.gz
    │   ├── dwi_b1000.bval
    │   └── dwi_b1000.bvec
    └── work_fsl/
```

在根目录打开终端，进到 `work_fsl`。第 01、02 节余下的命令都在这里执行。图中的 `../dwi_alps/` 指上一层的同级输入目录，图形界面用文件选择器选到相同文件即可。

```bash
mkdir -p subjects/Demo-A/work_fsl
cd subjects/Demo-A/work_fsl
pwd
fsl &
```

本次用 `dwi_alps` 内准备好的 **31 卷**，由 1 卷 b0 和 30 卷 b≈1000 s/mm² 组成。`.bval` 给出各卷的扩散权重，`.bvec` 给出方向。三份文件必须成套。这里演示的是单壳张量拟合，切勿直接套用其他采集的梯度表。

![主菜单里用到 BET brain extraction、FDT diffusion 和 FSLeyes。后两步 Eddy 和 DTIFIT 都从 FDT 进入。](../../theme/alps/steps/fsl-menu.png "主菜单")

## 先看第 0 卷

点 **FSLeyes → File → Add from file**，加载 `dwi_b1000.nii.gz`。选中该图层，用电影胶片按钮轮播，检查明显跳动、条带和整层信号缺失。再点一次停止，在右下角把 Volume 改回 0。

![看右下角 Volume。第 0 卷为本例 b0，提取脑掩膜用这一卷。](../../theme/alps/steps/volume-b0.png "Volume 0 · b0")
![这张是同一层的第 12 卷。不同扩散方向的亮度可以不同，注意是否有突发、成片的信号丢失。](../../theme/alps/steps/volume-dwi.png "Volume 12 · 扩散加权")

## 用 BET 生成二值掩膜

打开 **BET brain extraction**。本机默认 BET 模式直接选择这份 4D DWI 时会取第一卷。若版本提示不支持 4D，先用下方命令提取 `b0.nii.gz`，再选它作输入。

```bash
fslroi ../dwi_alps/dwi_b1000.nii.gz b0.nii.gz 0 1
```

1. 将 Output image 指向当前病例的 `work_fsl/nodif_brain`。选择输入后，软件可能把输出自动放回原图目录，请手动改回。
2. 本例 Fractional intensity threshold 设为 **0.25**。展开 Advanced options，勾选 **Output binary brain mask image**，点 Go。
3. 将 `nodif_brain_mask.nii.gz` 加到第 0 卷上。图层类型选 Mask，设红色，Opacity 约 35%。滚动查看上下层，检查是否漏掉脑组织或带进大片脑外结构。

> **为什么用 0.25？**　打开[附录 A · BET 七档阈值对照](bet.md)。先看额部，再切到后缘，比较 0.50 和 0.25。判断时既要看有没有漏掉脑组织，也要看是否包入过多脑外结构。

![图中的输出前缀是 nodif_brain。勾选二值掩膜后会额外生成带 _mask 的文件。](../../theme/alps/steps/bet.png "BET 填写")
![红色是掩膜保留的范围。底下仍有原始 b0，不能根据底图上还能看见颅外结构就判断掩膜失败。](../../theme/alps/steps/bet-review.png "红色掩膜核对")

**用命令完成同一步**　已经用 GUI 跑好就跳过。以下命令接上文单独提取的 b0。

```bash
bet b0.nii.gz nodif_brain -f 0.25 -m
fsleyes ../dwi_alps/dwi_b1000.nii.gz nodif_brain_mask.nii.gz -ot mask -mc 1 0 0 -a 35 &
```
