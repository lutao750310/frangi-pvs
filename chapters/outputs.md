# 查看和核对导出结果

点击「导出 NIfTI、CSV 和参数」，或使用脚本的 --run 选项。每次运行写入各自的 `work_pvs/frangi_results/时间戳/` 目录。

## 核对文件

| 文件 | 先看哪里 |
|---|---|
| `parameters.json` | threshold、min_mm3、max_mm3、flair_gate 和 scale_mm |
| `summary.csv` | 按 region 区分 BG 和 WM，再看 clusters、mm3、pct |
| `clusters.csv` | 以峰值 x、y、z 定位，查看 voxels 和 z_min、z_max |
| `steps.csv` | 阈值和 FLAIR 筛选后的体素数、成簇数量、因过小或过大被移除的簇数 |
| `WM_candidate.nii.gz` | 白质候选掩膜 |
| `BG_candidate.nii.gz` | 基底节核团候选掩膜 |

## 核算体积和占比

一个体素的体积等于三个方向的体素边长相乘。举例说，若边长为 1 × 0.5 × 0.5 mm，一个体素占 0.25 mm³，12 个体素合计 3 mm³。

候选体积分数等于候选体素数除以本区搜索体素数。pct 已经乘以 100，电子表格中请保持普通数值格式。BG 和 WM 的分母不同，百分比不能相加。

## 回看影像

在 FSLeyes 先加载 T1w_brain_restore，再加载两区候选掩膜。将 WM 设为黄色、BG 设为红色，按 clusters.csv 的峰值坐标定位并查看相邻层。

手工修改显示图层不会更新脚本导出的表格。需要人工修订时，另存掩膜并记录对应的原始结果目录。
