# 去颅骨与组织分割

在已配置 FSL 的终端运行 `fsl &` 打开主界面。下文路径均相对于 subjects/Sub01。若已有处理结果，请先用练习副本操作。

## BET 提取脑组织

打开 **BET Brain Extraction**。输入 `anat/T1w.nii.gz`，输出前缀填写 `work_pvs/T1w_brain`。Fractional intensity threshold 可以从 0.40 试起，选 Run robust brain centre estimation，在 Advanced options 勾选 Output binary brain mask image，点击 Go。

```bash
(cd subjects/Sub01/work_pvs && fsleyes ../anat/T1w.nii.gz T1w_brain_mask.nii.gz -cm red -a 35) &
```

滚动检查脑顶、额颞底和小脑。若明显切掉脑组织或包含大片眼眶、颈部，先调整提取设置，复查后再继续。[BET 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/structural/bet.html)

## FAST 估计组织成分

打开 **FAST Segmentation**，按表填写，点击 Go。

| 界面选项 | 设置 |
|---|---|
| Number of input channels | 1 |
| Input image | `work_pvs/T1w_brain.nii.gz` |
| Image type | T1-weighted |
| Output image(s) basename | `work_pvs/T1w_brain`，写到文件名前缀 |
| Number of classes | 3 |
| Output images | 同时勾选 Partial volume maps 和 Restored input |

在这个 T1 设置下，pve_0 估计脑脊液成分，pve_2 估计白质成分。打开 pve_2，检查高值区是否主要落在白质。再检查 restore 图中同类组织的亮度是否仍有明显不均匀。[FAST 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/structural/fast.html)

## FIRST 定位核团

仍然用 BET 的输出。`-b` 表示输入已去颅骨。运行完毕后确认标签文件和配准矩阵都已生成。

```bash
(cd subjects/Sub01/work_pvs && run_first_all -i T1w_brain.nii.gz -b -o T1_first)
```

叠加标签图，检查双侧核团的位置和边缘。FAST 提供组织成分，FIRST 进一步标明具体结构。脚本用双侧尾状核、壳核和苍白球建立 BG 搜索区，再从白质范围扣除 FIRST 标出的结构。[FIRST 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/structural/first.html)
