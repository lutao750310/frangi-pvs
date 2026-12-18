"""Shared numerical controls for the Frangi practical and its FSLeyes window."""
import argparse
import csv
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SCALES=(0.6,1.0,1.4)

def parse_args():
    p=argparse.ArgumentParser(description='按 run_frangi.py 顶部参数计算并导出 Frangi 候选。')
    p.add_argument('work',type=Path,nargs='?',default=ROOT.parent/'subjects/Sub01/work_pvs',
                   help='已完成预处理的 work_pvs 目录，默认使用 Sub01')
    p.add_argument('--compare',action='store_true',help='额外导出体积与响应阈值的单因素对照表')
    return p.parse_args()

def read_settings(values):
    def num(key,low,high,digits):
        x=values.get(key)
        if type(x) not in (int,float) or not math.isfinite(x) or not low<=x<=high or round(x,digits)!=x:
            raise ValueError(f'{key} 请填写 {low} 到 {high} 之间的数字，最多 {digits} 位小数。')
        return float(x)
    threshold=num('THRESHOLD',0.001,0.450,3)
    minimum=num('MIN_MM3',0.01,10.0,2)
    maximum=num('MAX_MM3',0.01,10000.,2)
    if maximum<minimum: raise ValueError('最大体积不能小于最小体积。')
    gate=values.get('USE_FLAIR')
    if type(gate) is not bool:raise ValueError('USE_FLAIR 请填写 True 或 False。')
    boundary=values.get('KEEP_WM_BOUNDARY',True)
    if type(boundary) is not bool:raise ValueError('KEEP_WM_BOUNDARY 请填写 True 或 False。')
    scale=values.get('SCALE_MM')
    if scale=='max':idx=-1
    elif type(scale) in (int,float) and scale in SCALES:idx=SCALES.index(scale)
    else:raise ValueError('SCALE_MM 请填写 "max"、0.6、1.0 或 1.4。')
    return dict(threshold=threshold,minimum=minimum,maximum=maximum,scale=idx,gate=gate,keep_boundary=boundary)

def print_results(case,result):
    cfg=result['cfg']
    n=math.ceil((cfg['min_mm3']-1e-6)/case.vox)
    print(f"\n尺度 {cfg['scale_mm']}  响应 ≥ {cfg['threshold']:.3f}  FLAIR 筛选 {'开' if cfg['flair_gate'] else '关'}")
    print(f"每体素 {case.vox:g} mm³，保留 {cfg['min_mm3']:g}–{cfg['max_mm3']:g} mm³，至少 {n} 个体素。")
    if case.keep_boundary:
        print('保留白质边界，涉及 %d 簇，请逐簇复核。'%sum(c['wm_boundary_voxels']>0 for c in result['clusters']))
    else:print('白质内缩 1 mm（旧版范围）。')
    for row,step in zip(result['summary'],result['steps']):
        print(f"{row['region']}  响应达标 {step['threshold_voxels']} → FLAIR 步骤后 {step['after_flair_voxels']} 体素")
        print(f"    连成 {step['before_volume_clusters']} 簇，过小 {step['too_small']}，过大 {step['too_large']}，"
              f"保留 {row['clusters']} 簇，共 {row['mm3']:.2f} mm³，占搜索区 {row['pct']:.4f}%")

def compare(case,opts,out):
    rows=[]
    for key,choices in [('minimum',[1.,2.,5.]),('threshold',[.04,.06,.08])]:
        for value in sorted(set(choices+[opts[key]])):
            args=dict(opts,**{key:value})
            if args['minimum']>args['maximum']:
                print('跳过大于体积上限的下限',value)
                continue
            r=case.calc(**args)
            bg,wm=r['summary']
            print(f"仅调 {key:9s}  {value:6.3f}    BG {bg['clusters']:4d} 簇    WM {wm['clusters']:4d} 簇")
            for region in r['summary']:
                rows.append(dict(vary=key,current=int(value==opts[key]),**r['cfg'],**region))
    with (out/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("两组对照分别固定其他参数。详见 comparison.csv，current=1 标记当前设置。")
