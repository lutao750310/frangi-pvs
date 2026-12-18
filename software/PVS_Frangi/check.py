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
def test_boundary():
    # A mixed cluster gains one voxel. Another cluster lies wholly on the rim.
    s=Session.__new__(Session)
    s.ref=nib.Nifti1Image(np.zeros((10,10,10)),np.eye(4))
    s.shape=s.ref.shape;s.vox=1.;s.keep_boundary=True
    s.meta=dict(spacing_mm=[1,1,1])
    s.xyz=np.array([[1,2,3,4,7,8],[1,3,3,3,7,7],[1,4,4,4,7,7]])
    s.v=np.full((3,6),.12,dtype=np.float32);s.reg=np.array([1,2,2,2,2,2],np.uint8)
    s.ok=np.ones(6,bool);s.boundary=np.array([0,0,0,1,1,1],bool)
    s._update_stats()
    a=s.calc(first_z=6)
    b=s.core_only().calc()
    assert [c['wm_boundary_voxels'] for c in a['clusters']]==[0,1,2]
    assert a['summary'][0]==b['summary'][0]
    assert [r['search_voxels'] for r in a['summary']]==[1,5,2]
    assert b['summary'][1]['search_voxels']==2 and b['summary'][1]['clusters']==1
    assert s.calc(maximum=2)['summary'][1]['voxels']==2
    from review_export import LiveReview
    live=LiveReview()
    live.update(s,a)
    assert live.summary()==a['summary']
    live.toggle(2)
    live.keep(3)
    assert live.summary()[1]['voxels']==2 and a['mask'].sum()==11
    live.update(s,s.calc(minimum=2))
    assert live.excluded=={1} and live.kept=={2} and live.selection==2
    core=s.core_only()
    live.update(core,core.calc())
    assert live.changed=={2} and not live.excluded and not live.kept
    live.update(s,s.calc(threshold=.45))
    assert not live.excluded and not live.rows and live.inactive==2
    live.update(s,a)
    assert live.excluded=={2} and live.kept=={3}
    live.toggle(2)
    assert live.summary()==a['summary']
    s.ok[3:]=False
    assert s.calc()['summary'][1]['voxels']==2
    assert s.calc(gate=False)['summary'][1]['voxels']==5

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
    test_boundary()
    if args.work:test_case(args.work)
