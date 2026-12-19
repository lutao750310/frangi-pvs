# 校正 DWI，拟合扩散张量

这一步最容易选错的是 **Gradient directions**。Eddy 读原始方向表，DTIFIT 读 Eddy 随头动旋转后的方向表。

## 给 Eddy 准备两个文本文件

**快速生成**　点代码框右上角的复制按钮，回到第 01 节已经进入 `work_fsl` 的终端，粘贴后按回车。脚本会读取 DWI 卷数，一次生成 `acqparams.txt` 和 `index.txt`。若任一文件已存在，脚本会停止，不覆盖原文件。

> **仅限所有卷使用同一采集设置。** `0 1 0 0.05` 是课堂演示的假设值，原始采集参数未能独立确认。脚本只读取卷数。用自己的 DWI 时，请先根据采集记录修改 `acq` 这一行，不能从 FLAIR 推断。若各卷设置不同，跳过脚本，按下方手动方法填写。

```bash
python3 - <<'PY'
from os.path import isfile, lexists
from subprocess import check_output

acq = "0 1 0 0.05"  # 课堂假设值
dwi = "../dwi_alps/dwi_b1000.nii.gz"
if not isfile(dwi):
    raise SystemExit("找不到 DWI，请检查当前目录和文件名。")
if lexists("acqparams.txt") or lexists("index.txt"):
    raise SystemExit("已有文件，未写入。请核对两份文件。")
n = int(check_output(["fslval", dwi, "dim4"]))
if n < 2:
    raise SystemExit("请检查输入是否为多卷 DWI。")
with open("acqparams.txt", "x") as a, open("index.txt", "x") as i:
    print(acq, file=a)
    print(" ".join(["1"] * n), file=i)
print(f"已生成两个文件，index.txt 共 {n} 个 1。")
PY
```

**手动填写**　也可以用纯文本编辑器在 `work_fsl` 里建这两个文件。已用脚本生成的可直接核对。

- `acqparams.txt` 每种设置写一行，前三列是 DWI 图像轴上的相位编码方向和正负号，第四列是总读出时间（秒）。
- `index.txt` 按 DWI 卷顺序写一行数字，每卷对应一个采集参数行号，从 1 开始。用空格分隔，b0 也计入。本例 31 卷都用第一行，所以写 31 个 `1`。

**运行 Eddy 前核对**　先看采集参数和每卷的行号，再比较最后两条命令的数字。本例都应为 `31`。缺文件或数量不符时，先检查当前目录和输入，再运行 Eddy。

```bash
cat acqparams.txt
cat index.txt
wc -w < index.txt
fslval ../dwi_alps/dwi_b1000.nii.gz dim4
```

本例没有反向 b0 或场图，未做磁敏感畸变校正。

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

**Eddy 要等多久？** 本例 31 卷，CUDA 版约 9 分钟。可先看[第 03 节的方向图](orient.md)。换电脑请参考[各步运行时间](index.md#timing)。

Eddy 结束后确认 `eddy_corr.nii.gz` 和 `eddy_corr.eddy_rotated_bvecs` 来自同一次运行。打开校正后的 DWI 逐卷复查，并查看 `eddy_corr.eddy_outlier_report`。本例原记录 `--repol=False`，检测到了离群切片，未自动替换。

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

张量拟合完成后，可以继续[用一张掩膜放四区](orient.md)，也可以[用 FSLeyes 画四张独立掩膜](four-masks.md)。两种方法共用这次拟合的输出。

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
