import math,numpy as np
from engine import Rig,sprite,atlas,save,M4
from paint import *
def aim(j0,a0,j1,a1):
    """bone from hip to ankle: rotation and scale to join j1->a1 (at rest j0->a0)"""
    d0=np.subtract(a0,j0).astype(float);d1=np.subtract(a1,j1).astype(float);L0=np.linalg.norm(d0);L1=np.linalg.norm(d1);d1/=max(L1,1e-6)
    rx=math.degrees(math.asin(np.clip(-d1[2],-1,1)));rz=math.degrees(math.atan2(d1[0],-d1[1]))
    # rot = Rx*Ry*Rz ; -y axis: after Rz -> (sin,-cos), after Rx
    rz=math.degrees(math.asin(np.clip(d1[0],-1,1)));rx=math.degrees(math.atan2(-d1[2],-d1[1]))
    return (rx,0,rz),L1/L0
class Human:
    """Biped skeleton with elastic legs. dims: hipY, legX, ankleY, waist, shoulder(x,y), elbowY, handY, neckY"""
    def __init__(s,**d):
        s.d=d;r=s.r=Rig();h=d['hipY'];r.bone('hip','root',(0,h,0));r.bone('torso','hip',(0,h+1,0));r.bone('head','torso',(0,d['neckY'],0))
        for sd,x in (('L',-1),('R',1)):
            sx,sy=d['shoulder'];r.bone('arm'+sd,'torso',(x*sx,sy,0));r.bone('fore'+sd,'arm'+sd,(x*sx,d['elbowY'],0));r.bone('hand'+sd,'fore'+sd,(x*sx,d['handY'],0))
            r.bone('leg'+sd,'root',(x*d['legX'],h,0));r.bone('foot'+sd,'root',(x*d['legX'],d['ankleY'],0))
    def pose(s,hip=(0,0,0),hipr=(0,0,0),torso=(0,0,0),ts=(1,1,1),head=(0,0,0),hs=1,armL=(0,0,0),armR=(0,0,0),foreL=(0,0,0),foreR=(0,0,0),handL=(0,0,0),handR=(0,0,0),footL=(0,0,0),footR=(0,0,0),footLr=(0,0,0),footRr=(0,0,0),tex=None,hide=(),**ex):
        from render import rot_matrix
        d=s.d;h=d['hipY'];p={'hip':dict(t=hip,r=hipr),'torso':dict(r=torso,s=ts),'head':dict(r=head,s=hs),'tex':tex or {},'hide':hide}
        for sd,x,a,f,ha,fo,fr in (('L',-1,armL,foreL,handL,footL,footLr),('R',1,armR,foreR,handR,footR,footRr)):
            p['arm'+sd]=dict(r=a);p['fore'+sd]=dict(r=f);p['hand'+sd]=dict(r=ha)
            j0=np.array((x*d['legX'],h,0.));a0=np.array((x*d['legX'],d['ankleY'],0.));pv=np.array((0,h,0.));j1=rot_matrix(*hipr)@(j0-pv)+pv+hip;a1=a0+fo
            r,k=aim(j0,a0,j1,a1);p['leg'+sd]=dict(t=tuple(j1-j0),r=r,s=(1/math.sqrt(max(k,.4)),k,1/math.sqrt(max(k,.4))));p['foot'+sd]=dict(t=fo,r=fr)
        for k,v in ex.items(): p[k]=v
        return p
def lerp(a,b,t): return a+(b-a)*t
def mixp(A,B,t):
    """blends pose parameters (dict of tuples/numbers); tex/hide are taken from B if t>=.5"""
    o={}
    for k in set(A)|set(B):
        a,b=A.get(k),B.get(k)
        if k in('tex','hide'): o[k]=b if (t>=.5 and b is not None) or a is None else a;continue
        if isinstance(a,dict) or isinstance(b,dict):
            a=a or {};b=b or {};o[k]={q:tuple(np.array(a.get(q,(1,1,1) if q=='s' else (0,0,0)))*(1-t)+np.array(b.get(q,(1,1,1) if q=='s' else (0,0,0)))*t) for q in set(a)|set(b)};continue
        z=(1,1,1) if k=='ts' else 1 if k=='hs' else (0,0,0); a=z if a is None else a;b=z if b is None else b
        o[k]=float(a)*(1-t)+float(b)*t if np.isscalar(a) and np.isscalar(b) else tuple(np.array(a,float)*(1-t)+np.array(b,float)*t)
    return o
def addp(A,B,k=1):
    o=dict(A)
    for q,b in B.items():
        if q in('tex','hide'): o[q]=b;continue
        if isinstance(b,dict): o[q]=mixp({q:A.get(q,{})},{q:b},1)[q];continue
        a=A.get(q,(1,1,1) if q=='ts' else 1 if q=='hs' else (0,0,0));z=1 if q in('ts','hs') else 0
        o[q]=tuple(np.array(a,float)+(np.array(b,float)-z)*k) if not np.isscalar(a) else a+(b-z)*k
    return o
