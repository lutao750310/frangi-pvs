# 把 FLAIR 对齐到 T1

筛选时需要在同一位置读取 T1 和 FLAIR 信号。先确认两张原图属于同一位受试者，检查方向、覆盖范围和运动伪影。

## 设置 FLIRT

在 **FLIRT Linear Registration** 中选择 Input image → Reference image。参考图保持固定，输入图变换到参考图的网格。

| 界面选项 | 设置 |
|---|---|
| Reference image | `anat/T1w.nii.gz` |
| Input image | `anat/FLAIR.nii.gz` |
| Model / DOF | Rigid Body，6 参数 |
| Output image | `work_pvs/FLAIR_in_T1` |
| Advanced Options → Cost Function | Normalised Mutual Information |
| Search | 起始姿态不确定时保留旋转搜索。确认起始已接近时可选 Already virtually aligned |

点击 Go，等待输出完成。[FLIRT 说明](https://fsl.fmrib.ox.ac.uk/fsl/docs/registration/flirt/faq.html)

## 交替查看两种影像

```bash
(cd subjects/Sub01/work_pvs && fsleyes ../anat/T1w.nii.gz FLAIR_in_T1.nii.gz) &
```

1. 选中上层 FLAIR，先降低 Opacity，交替开关图层。
2. 在轴位比较双侧脑室边缘，换到矢状位核对胼胝体，再从冠状位比较中线和脑表面。
3. 查看相邻层。若同一方向的错位持续存在，回查两张原图、参考图顺序和 Search 设置，再做配准。

## 确认输入

```bash
bash PVS_Frangi/check_inputs.sh
```

出现「输入检查通过」后，另开一个空白的 FSLeyes 窗口运行面板。不要把两个病例叠在同一个分析窗口中。
