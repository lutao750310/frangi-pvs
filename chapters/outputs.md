# 查看和核对导出结果

**只要自动结果**　点「仅导出自动候选」，或用脚本 `--run`。每次分别写入 `work_pvs/frangi_results/自动时间戳/`。

**要保存人工决定**　点「保存自动候选和复核结果」，同时得到上述自动目录和 `work_pvs/frangi_review/自动时间戳/review_复核时间戳/`。用同一个自动时间戳配对。每次切换参数前先保存要保留的一对结果。

## 核对文件

| 文件 | 先看哪里 |
|---|---|
| `parameters.json` | version、threshold、min_mm3、max_mm3、flair_gate、keep_wm_boundary 和 scale_mm |
| `summary.csv` | 按 region 区分 BG 和 WM，再看 clusters、mm3、pct |
| `clusters.csv` | 以峰值 x、y、z 定位，查看 voxels 和 z_min、z_max |
| `steps.csv`（自动目录） | 阈值和 FLAIR 筛选后的体素数、成簇数量、因过小或过大被移除的簇数 |
| `WM_candidate.nii.gz` | 白质候选掩膜 |
| `BG_candidate.nii.gz` | 基底节核团候选掩膜 |

## 请先查复核进度

复核目录的 `summary.csv` 统计当前计入的簇。`clusters.csv` 只列计入行。查看 `review.csv` 的 `source_id`、峰值坐标和 `review_status`，可以找回排除记录。保留同批自动结果和原图，便于追查。

| review_status | 当前是否计入 | 含义 |
|---|---|---|
| auto | 是 | 尚无明确决定 |
| kept | 是 | 已确认保留 |
| excluded | 否 | 已排除整簇 |
| recheck | 是 | 参数变化后需要再看 |

只要还有 auto 或 recheck，就按部分复核记录。拿不准的候选可记在[附录 A 的空白疑点表](appendix.md)，保留原编号和两次导出时间戳。汇总时每位受试者、每访视、每套参数、每个版本、每区各一行。分开报告自动与复核结果。

## 核算体积和占比

一个体素的体积等于三个方向的体素边长相乘。举例说，若边长为 1 × 0.5 × 0.5 mm，一个体素占 0.25 mm³，12 个体素合计 3 mm³。

候选体积分数等于候选体素数除以本区搜索体素数。pct 已经乘以 100，电子表格中请保持普通数值格式。BG 和 WM 的分母不同，百分比不能相加。

## 回看影像

在 FSLeyes 先加载 T1w_brain_restore，再加载两区候选掩膜。将 WM 设为黄色、BG 设为红色，按 clusters.csv 的峰值坐标定位并查看相邻层。

在空白 FSLeyes 选择 File → Run script，运行 `PVS_Frangi/Review.py`，打开含 review.csv 的复核目录或原自动目录，点「继续调参并复核」。保持原图、自动结果和目录结构完整。隐藏图层不改变统计。
