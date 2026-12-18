# 去颅骨与组织分割

在已配置 FSL 的终端运行 `fsl &` 打开主界面。下文界面路径均相对于 `subjects/Sub01`。命令在项目根目录执行。同一步用界面或命令任选一种。若已有处理结果，请先用练习副本操作。

## BET 提取脑组织

打开 **BET Brain Extraction**。输入 `anat/T1w.nii.gz`，输出前缀填写 `work_pvs/T1w_brain`。Fractional intensity threshold 可以从 0.40 试起，选 Robust brain centre estimation，在 Advanced options 勾选 Output binary brain mask image，点击 Go。

![BET · 选择 Robust brain centre estimation，设 0.40，在 Advanced options 中勾选输出二值脑掩膜。](../theme/steps/bet.png)

用命令计算时执行下面这一行。

```bash
(cd subjects/Sub01/work_pvs && bet ../anat/T1w.nii.gz T1w_brain -R -f 0.40 -m)
```

两种方式完成后，都可以这样打开叠图检查脑轮廓。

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

![FAST · 上方输入去颅骨的 T1。下方填写输出前缀，确认 3 类、Partial volume maps 和 Restored input。](../theme/steps/fast.png)

对应命令如下。

```bash
(cd subjects/Sub01/work_pvs && fast -t 1 -n 3 -B -o T1w_brain T1w_brain.nii.gz)
```

在这个 T1 设置下，pve_0 估计脑脊液成分，pve_2 估计白质成分。打开 pve_2，检查高值区是否主要落在白质。再检查 restore 图中同类组织的亮度是否仍有明显不均匀。[FAST 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/structural/fast.html)

## FIRST 定位核团

仍然用 BET 的输出。`-b` 表示输入已去颅骨。运行完毕后确认标签文件和配准矩阵都已生成。

```bash
(cd subjects/Sub01/work_pvs && run_first_all -i T1w_brain.nii.gz -b -o T1_first)
```

在 FSLeyes 中打开原 T1，叠加 `T1_first_all_fast_firstseg.nii.gz`，选 Label，调低不透明度，对照侧脑室看双侧核团的位置。保留 `T1w_brain_to_std_sub.mat`，供后续脚本把标准空间的图谱映回个体 T1。FIRST 的标签已经在个体 T1 网格上。

![从左到右看同一轴位的 BET 轮廓、FAST 白质成分、FIRST 标签。右图只着色显示本流程选用的核团。](../theme/steps/segmentation.png)

FAST 提供组织成分，FIRST 进一步标明具体结构。脚本用双侧尾状核、壳核和苍白球建立 BG 搜索区，再从白质范围扣除 FIRST 标出的结构。[FIRST 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/structural/first.html)
