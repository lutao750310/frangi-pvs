# 安装与输入检查

在装有 FSL 的 Linux 电脑上完成这一步。面板需要图形桌面，使用终端计算可以不打开 FSLeyes。

## 下载脚本

[下载 PVS_Frangi 脚本包（ZIP）](../docs/PVS_Frangi.zip)。解压后保留整个文件夹，和 subjects 放在同一级。脚本包不含 FSL 或病例。

本工具在 FSL 6.0.7.19、FSLeyes 1.16.2 上测试。使用 FSL 自带的 Python、NumPy、SciPy、NiBabel 和 Harvard–Oxford 图谱。图形面板还使用 wxPython。安装可参阅 [FSL 官方指南](https://fsl.fmrib.ox.ac.uk/fsl/docs/install/index.html)。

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

只有两张原图时先做[脑组织分割](segmentation.md)和[配准](registration.md)。需要三维结构像，空间单位为 mm，T1 网格无剪切，各方向体素边长约 0.25–1 mm。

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

检查通过后仍要在 FSLeyes 查看实际对齐情况。文件头一致只能说明可以在同一网格叠放。

## 换另一位受试者

在命令末尾加上对应的工作目录。双引号可保留路径中的空格。

```bash
bash PVS_Frangi/check_inputs.sh "/data/Case 02/work_pvs"
bash PVS_Frangi/launch.sh "/data/Case 02/work_pvs"
```
