# 安装与输入检查

在装有 FSL 的 Linux 电脑上完成这一步。面板需要图形桌面，使用终端计算可以不打开 FSLeyes。课前可按[各步运行时间](index.md#index-h5)预留计算时间。

## 下载脚本

[下载 PVS_Frangi 脚本包（ZIP）](../docs/PVS_Frangi.zip)。解压后保留整个文件夹，和 subjects 放在同一级。脚本包不含 FSL 或病例。

本工具在 FSL 6.0.7.19、FSLeyes 1.16.2 上测试。使用 FSL 自带的 Python、NumPy、SciPy、NiBabel 和 Harvard–Oxford 图谱。图形面板还使用 wxPython。安装可参阅 [FSL 官方指南](https://fsl.fmrib.ox.ac.uk/fsl/docs/install/index.html)。

**先认准脚本入口。** 在空白的 FSLeyes 窗口打开 File，选择靠近底部的 Run script。原始 T1 用 `T1_grid_check.py` 预检，完成预处理后用 `Frangi.py`，恢复已有复核结果用 `Review.py`。

![FSLeyes · File → Run script。先选择脚本，再按弹窗提示选择文件或工作目录。](../theme/steps/menu.png)

## 准备目录

以下用 Sub01 表示一个练习目录。给每位受试者单独建目录，避免不同人的标签和变换矩阵混用。

```text
project/
├── PVS_Frangi/
│   ├── launch.sh
│   ├── run_frangi.py
│   └── … 其余文件也要保留
└── subjects/Sub01/
    ├── anat/
    │   ├── T1w.nii.gz
    │   └── FLAIR.nii.gz
    └── work_pvs/
```

在 project 目录右键打开终端。本手册的命令都从这里运行。首次创建工作目录可执行下面的命令。

```bash
mkdir -p subjects/Sub01/work_pvs
```

## 预检原始 T1 网格

在 FSLeyes 选 **File → Run script**，打开 `PVS_Frangi/T1_grid_check.py`，再选择原始 T1 文件。也可以从项目根目录用命令预检。两种方法都只读取文件头。

```bash
"$FSLDIR/bin/python" PVS_Frangi/T1_grid_check.py subjects/Sub01/anat/T1w.nii.gz
```

![网格检查通过的提示。示例中三个方向约为 1 × 0.5 × 0.5 mm。这里只查网格，后面还要核对六个输入。](../theme/steps/grid.png)

通过后再做[脑组织分割](segmentation.md)和[配准](registration.md)。需要三维结构像，空间单位为 mm，T1 网格无剪切，各方向体素边长均须 ≥ 0.24 且 < 1.001 mm。按 FAST 校正后 T1 的仿射矩阵核对，任一方向 1.002、1.1 或 1.2 mm 都会被拒绝。不要修改影像头或用简单插值绕过限制。

## 核对六个文件

预处理结束后，在 work_pvs 目录中应找到以下文件。

| 来自 | 输出 |
|---|---|
| FAST | `T1w_brain_restore.nii.gz` |
| FAST | `T1w_brain_pve_0.nii.gz` |
| FAST | `T1w_brain_pve_2.nii.gz` |
| FIRST | `T1_first_all_fast_firstseg.nii.gz` |
| FIRST | `T1w_brain_to_std_sub.mat` |
| FLIRT | `FLAIR_in_T1.nii.gz` |

```bash
bash PVS_Frangi/check_inputs.sh
```

核对脚本显示的版本、白质范围和三轴边长。检查通过后仍要在 FSLeyes 查看实际对齐情况。文件头一致只能说明可以在同一网格叠放。

## 换另一位受试者

在命令末尾加上对应的工作目录。双引号可保留路径中的空格。

```bash
bash PVS_Frangi/check_inputs.sh "/data/Case 02/work_pvs"
bash PVS_Frangi/launch.sh "/data/Case 02/work_pvs"
```
