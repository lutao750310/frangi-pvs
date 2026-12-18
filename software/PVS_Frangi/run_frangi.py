"""Frangi 实操脚本。保存后运行 bash PVS_Frangi/launch.sh --run，也可直接打开面板。"""

# ===== 只改这一段。建议第一次把 MIN_MM3 从 1.0 改成 2.0，再试 5.0 =====
MIN_MM3   = 1.0     # 每一簇至少多大？单位 mm³，范围 0.01 到 10.00
THRESHOLD = 0.060   # 每个体素的管状响应下限，范围 0.001 到 0.450
USE_FLAIR = True    # True 排除 FLAIR 高信号和无信号体素，False 关闭这一步
KEEP_WM_BOUNDARY = True  # 保留白质边界，False 使用旧版内缩 1 mm 的范围
SCALE_MM  = "max"   # "max" 取三种尺度中最大响应，单尺度可填 0.6、1.0 或 1.4
MAX_MM3   = 50.0    # 单簇体积上限，单位 mm³
# ===== 参数到此结束。修改后保存，重新运行。下方是计算顺序 =====


def main():
    from engine import Session, prepare
    from controls import read_settings, compare, print_results, parse_args

    args = parse_args()
    options = read_settings(globals())

    # 1. 用同一病例的 FAST、FIRST 和配准结果确定搜索区，计算 T1 多尺度暗管响应。
    #    相同输入的三张响应图可复用，改阈值或体积时无需重做滤波。
    cache = prepare(args.work)
    case = Session(args.work, cache)
    if not options.pop("keep_boundary"):
        case = case.core_only()

    # 2. 各体素先过响应阈值。启用 FLAIR 时再排除高信号及无信号体素。
    #    在 BG、WM 内分别连成簇，再按体积筛选。簇体积 = 体素数 × 单体素体积。
    result = case.calc(**options)
    print_results(case, result)

    # 3. 当前设置单独保存。--compare 另做单因素对照，不改变上面的主结果。
    output = case.export(result)
    print("本次输出", output)
    if args.compare:
        compare(case, options, output)


if __name__ == '__main__':
    import sys
    import subprocess
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as error:
        sys.exit(f"未完成计算，请核对参数、预处理文件及 FSL 环境。\n{error}")
