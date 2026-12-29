import numpy as np
from kit import FACES, hexc, face_size, to_rgb, part, mirror, weave_fur, lock_fur, tip_fur, noise_field, stretch, light_map
def pal(*h): return [hexc(c) for c in h]
FL={'top':1,'front':0,'left':0,'right':0,'back':-1,'bottom':-2}
def rgba(img,a=1.0): return np.concatenate([img[...,:3],np.full(img.shape[:2]+(1,),float(a))],-1)
def cloth(h,w,base,seed,fold=1.0,hem=True):
    r=np.random.default_rng(seed);y,x=np.mgrid[0:h,0:w];f=base+.35-1.1*y/max(h-1,1)
    for _ in range(max(1,w//4)):
        c=r.uniform(0,w);ln=r.uniform(-.25,.25);wd=r.uniform(.7,1.5);st=r.uniform(-2,h*.5);g=(y>=st)
        f=f+fold*np.exp(-((x-c-ln*y)/wd)**2)*g-fold*.8*np.exp(-((x-c-ln*y-wd*1.5)/(wd*.8))**2)*g
    i=np.round(f).astype(int)
    if hem and h>4: i[-1]=base-2
    return i
def skin(h,w,base,seed,amt=.9):
    y,x=np.mgrid[0:h,0:w];f=base+.4-1.0*y/max(h-1,1)+(stretch(noise_field(h,w,seed,3))-.5)*amt;return np.round(f).astype(int)
def furi(h,w,base,seed,dirn='down',amp=1): 
    y=np.mgrid[0:h,0:w][0];k,_=weave_fur(h,w,seed,lo=-2,hi=2,direction=dirn);k=np.sign(k)*(np.abs(k)>1);return np.round(base+.3-1.0*y/max(h-1,1)).astype(int)+k*amp
def rock(h,w,base,seed,n=1.6):
    r=np.random.default_rng(seed);f=base+(stretch(noise_field(h,w,seed,3.2))-.5)*n*1.6-.8*np.mgrid[0:h,0:w][0]/max(h-1,1);i=np.round(f).astype(int)
    for _ in range(max(1,h*w//28)):
        y,x=int(r.integers(0,h)),int(r.integers(0,w))
        for _ in range(int(r.integers(2,5))):
            if 0<=y<h and 0<=x<w: i[y,x]=base-2; 
            if 0<=y-1<h and 0<=x<w: i[y-1,x]=max(i[y-1,x],base+1)
            x+=int(r.integers(-1,2));y+=int(r.integers(0,2))
    return i
def wood(h,w,base,seed,vert=True):
    r=np.random.default_rng(seed);H,W=(h,w) if vert else (w,h);c=r.integers(-1,2,W);i=np.zeros((H,W),int)+base+c[None];
    for x in range(W):
        for y in range(H):
            if r.random()<.16: i[y,x]+=r.choice([-1,1])
    return i if vert else i.T
def crystal(h,w,seed,n=8):
    r=np.random.default_rng(seed);y,x=np.mgrid[0:h,0:w];s=(x*1.0+np.abs(((y+r.integers(0,9))%9)-4)*.8+r.integers(0,6));k=(s//3).astype(int);t=r.integers(2,n-2,64)[k%64];t=np.where(s%3<1,t+1,t);t=t+np.round(1.2-2.2*y/max(h-1,1)).astype(int);return np.clip(t,0,n-1)
def glow(img,mask=None,a=2.0):
    o=rgba(img);o[...,3]=np.where(np.ones(o.shape[:2],bool) if mask is None else mask,a,1.0);return o
def art(rows,cols,bg=None):
    """ASCII drawing: cols = {char: '#hex' | (hex,'glow') | None(transparent)}; '.' keeps the background"""
    h,w=len(rows),max(map(len,rows));o=np.zeros((h,w,4)) if bg is None else rgba(bg).copy() if bg.shape[-1]==3 else bg.copy()
    for y,r in enumerate(rows):
        for x,c in enumerate(r):
            if c in '. ' : continue
            v=cols[c]
            if v is None: o[y,x,3]=0;continue
            g=isinstance(v,tuple);o[y,x,:3]=hexc(v[0] if g else v);o[y,x,3]=2.0 if g else 1.0
    return o
def box(f,t,fn,tr=(),faces=FACES,**k):
    """fn(face,h,w)->RGB/RGBA image or None"""
    tex={}
    for fc in FACES:
        h,w=face_size(f,t,fc);tex[fc]=fn(fc,h,w) if fc in faces else None
    p=part(f,t,tex,tr);p.update(k);return p
def card(c,img,tr=(),axis='z'):
    """double-sided plane centered on c (x,y,z)"""
    h,w=img.shape[:2];x,y,z=c;tex={k:None for k in FACES}
    if axis=='z': tex['front']=img;f,t=(x-w/2,y-h/2,z),(x+w/2,y+h/2,z)
    elif axis=='x': tex['right']=img;f,t=(x,y-h/2,z-w/2),(x,y+h/2,z+w/2)
    else: tex['top']=img;f,t=(x-w/2,y,z-h/2),(x+w/2,y,z+h/2)
    return {'from':f,'to':t,'tex':tex,'tr':list(tr),'double':True}
def solid(p,i): return to_rgb(i,p)
