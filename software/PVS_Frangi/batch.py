import argparse
from pathlib import Path
from engine import prepare,Session,SCALES
p=argparse.ArgumentParser(description='Frangi PVS demonstration: prepare, compute, or export.')
p.add_argument('work',type=Path)
p.add_argument('--prepare',action='store_true')
p.add_argument('--threshold',type=float,default=.06)
p.add_argument('--scale',type=float,choices=SCALES)
p.add_argument('--no-flair',action='store_true')
p.add_argument('--first-z',type=int)
p.add_argument('--minimum',type=float,default=1.)
p.add_argument('--maximum',type=float,default=50.)
p.add_argument('--wm-core-only',action='store_true',help='使用原版内缩 1 mm 的白质范围')
args=p.parse_args()
cache=prepare(args.work)
if not args.prepare:
    s=Session(args.work,cache)
    if args.wm_core_only:s=s.core_only()
    r=s.calc(args.threshold,-1 if args.scale is None else SCALES.index(args.scale),not args.no_flair,
             args.minimum,args.maximum,args.first_z)
    for row in r['summary']:print(row)
    print(s.export(r))
