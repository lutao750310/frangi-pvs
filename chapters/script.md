# 修改脚本与复算

用文本编辑器打开 `PVS_Frangi/run_frangi.py`，找到文件开头的六行。先保存默认结果，再修改一个参数。

## 可调参数

```python
MIN_MM3   = 1.0     # 每簇最小体积
THRESHOLD = 0.060   # 每个体素的响应下限
USE_FLAIR = True    # 是否应用 FLAIR 筛选
KEEP_WM_BOUNDARY = True  # False 使用旧版内缩 1 mm 的白质范围
SCALE_MM  = "max"   # 或填 0.6、1.0、1.4
MAX_MM3   = 50.0    # 每簇最大体积
```

以上内容写在 Python 文件中。保留英文小数点、引号和大小写。最小体积支持 0.01–10.00 mm³，阈值支持 0.001–0.450。

## 复算一次

将 MIN_MM3 改成 5.0，其他五行不动。保存后回到项目根目录运行下列命令。

```bash
bash PVS_Frangi/launch.sh --run
```

按终端的「本次输出」路径打开 summary.csv。把面板的体积下限也调至 5 mm³，核对同病例、同参数下的 BG、WM 自动结果。若已有人工排除，比较「仅导出自动候选」的表。脚本不会应用人工决定。

面板只在打开时读取脚本。中途修改文件需重开面板。点「恢复脚本参数」恢复本窗口打开时的设置。面板内部操作不会改写脚本。

## 批量比较参数

将 MIN_MM3 改回 1.0 并保存，再运行下方命令。

```bash
bash PVS_Frangi/launch.sh --compare
```

额外生成的 comparison.csv 包含两组对照。按 vary 列分组，minimum 组只改体积，threshold 组只改响应。每组 current=1 标注当前设置。程序只导出当前设置对应的一套影像。
