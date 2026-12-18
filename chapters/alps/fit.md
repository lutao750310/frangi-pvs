# 校正 DWI，拟合扩散张量

这一步最容易选错的是 **Gradient directions**。Eddy 读原始方向表，DTIFIT 读 Eddy 随头动旋转后的方向表。

## 给 Eddy 准备两个文本文件

用纯文本编辑器在 `work_fsl` 里新建下面两份文件。先从采集记录确认这批 DWI 的设置。示例假设所有卷使用同一个设置。`acqparams.txt` 一行四个数，`index.txt` 一行 31 个 1，表示每卷都用第一行采集设置。已存在文件时先核实，不要覆盖其他病例的参数。

```bash
cat acqparams.txt
wc -w index.txt
fslval ../dwi_alps/dwi_b1000.nii.gz dim4
```

上面三条命令用于核对。`acqparams.txt` 的前三列表示 DWI 图像轴上的相位编码方向与正负号，第四列是总读出时间（秒）。`index.txt` 的数字个数应等于 DWI 卷数，每个数字对应前一个文件的行号，从 1 开始。

> **先核实采集信息。** 课堂旧记录中的 `0 1 0 0.05` 是假设值，原始相位编码方向和总读出时间未能独立确认。不要从 FLAIR 推断或直接照抄。若有多种采集设置，按实际顺序填写各卷的行号。本例没有反向 b0 或场图，未做磁敏感畸变校正。

## Eddy 填写与验收

在 FSL 主菜单点 **FDT diffusion**，顶部选择 **Eddy current & motion correction / Outlier detection**。填完先对照下图，再点 Go。

![输入原始 DWI、脑掩膜、原 bvec 和 bval、两个文本文件。Topup basename 留空，输出前缀写 eddy_corr。](../../theme/alps/steps/eddy.png "Eddy")

| 栏目 | 选择的文件 |
|---|---|
| Diffusion weighted data | `../dwi_alps/dwi_b1000.nii.gz` |
| Binary brain mask | `nodif_brain_mask.nii.gz` |
| Gradient directions | `../dwi_alps/dwi_b1000.bvec` |
| b values | `../dwi_alps/dwi_b1000.bval` |
| Acquisition parameters file | `acqparams.txt` |
| Index file | `index.txt` |
| Topup basename | 本例留空 |
| Output basename | `eddy_corr`，填写前缀，不要新建同名文件夹 |

**等待时可以做什么？** 查看第 03 节的方向图。Eddy 结束后确认 `eddy_corr.nii.gz` 和 `eddy_corr.eddy_rotated_bvecs` 来自同一次运行。打开校正后的 DWI 逐卷复查，并查看 `eddy_corr.eddy_outlier_report`。本例原记录 `--repol=False`，检测到了离群切片，未自动替换。

## DTIFIT 保存六卷张量

在 FDT 顶部切到 **DTIFIT Reconstruct diffusion tensors**，勾选 **Specify input files manually**。展开 Advanced Options，本机界面中的 **Do not save tensor 保持不勾选**。

![看中间一行 Gradient directions，文件结尾是 .eddy_rotated_bvecs。点 Go 前再次确认最下方 Do not save tensor 未勾选。](../../theme/alps/steps/dtifit.png "DTIFIT")

| 栏目 | 选择的文件 |
|---|---|
| Diffusion weighted data | `eddy_corr.nii.gz` |
| BET binary brain mask | `nodif_brain_mask.nii.gz` |
| Output basename | `dti` |
| Gradient directions | **`eddy_corr.eddy_rotated_bvecs`** |
| b values | `../dwi_alps/dwi_b1000.bval` |

结束后检查文件。第一条应看到三份图像，第二条应返回 6，第三条应返回 3。

```bash
ls -lh dti_tensor.nii.gz dti_FA.nii.gz dti_V1.nii.gz
fslval dti_tensor dim4
fslval dti_V1 dim4
```

## 命令行备选

下面两条命令分别对应上面的 Eddy 和 DTIFIT，已用 GUI 完成的步骤不用重复。不要让 GUI 和终端同时写入同一个前缀。参数选项与本次使用的 FSL 配套，其他版本以本机说明为准。

```bash
eddy --imain=../dwi_alps/dwi_b1000.nii.gz --mask=nodif_brain_mask.nii.gz \
  --bvecs=../dwi_alps/dwi_b1000.bvec --bvals=../dwi_alps/dwi_b1000.bval \
  --acqp=acqparams.txt --index=index.txt --out=eddy_corr
```

```bash
dtifit -k eddy_corr.nii.gz -o dti -m nodif_brain_mask.nii.gz \
  -r eddy_corr.eddy_rotated_bvecs -b ../dwi_alps/dwi_b1000.bval --save_tensor
```

软件说明可查 [FSL Eddy 输入和输出](https://fsl.fmrib.ox.ac.uk/fsl/docs/diffusion/eddy/users_guide/index.html) 与 [DTIFIT 张量定义](https://fsl.fmrib.ox.ac.uk/fsl/docs/diffusion/dtifit.html)。
