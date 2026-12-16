"""Synthetic polarity & geometry checks, and optional redo of case consistency tests."""
import argparse
from engine import *
def test_synthetic():
    for spacing in (np.array([1.,.5,.5]),np.array([.5,.5,.5])):
        p=np.indices((41,41,41)).astype('float32')-20
        p*=spacing[:,None,None,None]
        center=(np.array([20]),)*3
        for sigma in SCALES:
            def score(a):return float(response(a,center,spacing,sigma)[0])
            flat=score(np.ones_like(p[0]))
            sheet=score(1-.5*np.exp(-p[0]**2/2))
            sphere=score(1-.5*np.exp(-(p*p).sum(0)/2))
            tubes=[]
            for axis in range(3):
                profile=.5*np.exp(-sum(p[k]**2 for k in range(3) if k!=axis)/2)
                tubes.append(score(1-profile))
                assert score(1+profile)<1e-7
            assert min(tubes)>max(sheet,flat,sphere)
            print('mm',spacing,'sigma',sigma,'dark tubes',np.round(tubes,4),'sphere',round(sphere,4))
def test_case(w):
    s=Session(w,prepare(w))
    for tau,idx,gate in [(.04,-1,True),(.06,-1,True),(.08,-1,True),(.06,0,True),(.06,1,True),(.06,2,True),(.06,-1,False),(.99,-1,True)]:
        r=s.calc(tau,idx,gate)
        assert np.all(r['score'][r['mask']>0]>=tau)
        assert np.all(s.reg[r['mask']>0]==r['mask'][r['mask']>0])
        if gate:assert np.all(s.ok[r['mask']>0])
        for i,a in enumerate(r['summary'],1):
            m=s.dense(r['mask']==i)
            ll,n=ndi.label(m,structure=CONN)
            assert n==a['clusters'] and m.sum()==a['voxels']
            assert all(m[c['x'],c['y'],c['z']] for c in r['clusters'] if c['region']==a['region'])
            counts=np.bincount(ll.ravel())[1:]*s.vox
            assert np.all((counts>=1.-1e-6)&(counts<=50.+1e-6))
            del ll
        print(tau,idx,gate,[(a['clusters'],a['mm3']) for a in r['summary']])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',nargs='?',type=Path)
    args=p.parse_args()
    test_synthetic()
    if args.work:test_case(args.work)
