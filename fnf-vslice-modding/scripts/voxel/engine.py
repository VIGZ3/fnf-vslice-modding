import ctypes as C, math, os, numpy as np, cv2
from kit import part, mirror, face_size, hexc, to_rgb, FACES
from render import rot_matrix
HERE=os.path.dirname(os.path.abspath(__file__))
SO=os.path.join(HERE,'libvox.so')
if not os.path.exists(SO):
    import subprocess;subprocess.run(['gcc','-O3','-march=native','-ffast-math','-fopenmp','-shared','-fPIC','-o',SO,os.path.join(HERE,'vox.c'),'-lm'],check=True)
L=C.CDLL(SO)
FC=('front','back','right','left','top','bottom')
PART=np.dtype([('M','f4',12),('I','f4',12),('f','f4',3),('t','f4',3),('c','f4',3),('r','f4'),('tex','i4',6),('tw','i4',6),('th','i4',6),('dbl','i4'),('grp','i4')])
GRP=np.dtype([('c','f4',3),('r','f4'),('a','i4'),('b','i4')])
P=C.c_void_p;F=C.c_float;I=C.c_int
class Scene(C.Structure):
    _fields_=[('nx',I),('ny',I),('nz',I),('grid',P),('light',P),('sky',P),('btex',P),('emis',P),('flags',P),('nparts',I),('parts',P),('ngrps',I),('grps',P),('atlas',P),
    ('cam',F*3),('right',F*3),('up',F*3),('fwd',F*3),('fov',F),('cx',F),('cy',F),('sun',F*3),('sunc',F*3),('skyt',F*3),('skyb',F*3),('amb',F*3),('ambg',F*3),('fog',F*3),('fogd',F),('fogh',F),('fogy',F),
    ('rim',F*3),('rimc',F*3),('npl',I),('pl',P),('transparent',I),('zmin',F),('zmax',F),('spp',I),('ao',I),('aor',F),('vol',I),('volk',F),('sunsize',F),('time',F),('stars',I),('partamb',F)]
_s=(I*3)();L.vox_sizes(_s);assert list(_s)==[PART.itemsize,GRP.itemsize,C.sizeof(Scene)],(list(_s),PART.itemsize,GRP.itemsize,C.sizeof(Scene))
def lin(h): return tuple(float(v)**2.2 for v in hexc(h)) if isinstance(h,str) else tuple(h)
def M4(R=np.eye(3),t=(0,0,0)):
    m=np.eye(4);m[:3,:3]=R;m[:3,3]=t;return m
def xform(tr):
    m=np.eye(4)
    for e in tr:
        pv=np.asarray(e[0],float);R=rot_matrix(*e[1]);mv=np.asarray(e[2],float) if len(e)>2 else 0;sc=np.diag(np.ones(3)*np.asarray(e[3],float)) if len(e)>3 else np.eye(3)
        A=R@sc; m=M4(A,pv-A@pv+mv)@m
    return m
class Rig:
    """Bones + 3dixel parts. pose = {bone:{r:,t:,s:}}, texture variants with pose['tex']={part:key}"""
    def __init__(s): s.bones={'root':(None,np.zeros(3))};s.parts=[];s.names={};s.variants={};s.order=['root']
    def bone(s,n,parent,pivot): s.bones[n]=(parent,np.asarray(pivot,float));s.order.append(n);return n
    def add(s,p,bone='root',name=None):
        for q in (p if isinstance(p,list) else [p]):
            q=dict(q);q['bone']=bone;s.parts.append(q)
            if name: s.names[name]=len(s.parts)-1
    def variant(s,name,face,key,img): s.variants[(name,face,key)]=img
    def build(s):
        at=[];off=0;n=len(s.parts);s.base=np.zeros(n,PART);s.local=[];s.vo={}
        def put(img):
            nonlocal off
            im=np.asarray(img,float); a=np.ones(im.shape[:2]+(1,)) if im.shape[-1]==3 else im[...,3:4]
            im=np.concatenate([np.clip(im[...,:3],0,1)**2.2,a],-1).astype('f4');at.append(im.reshape(-1,4));o=off;off+=im.shape[0]*im.shape[1];return o,im.shape[1],im.shape[0]
        for i,p in enumerate(s.parts):
            b=s.base[i];b['f']=p['from'];b['t']=p['to'];b['dbl']=1 if p.get('double') else 0
            for k,fc in enumerate(FC):
                im=p['tex'].get(fc)
                if im is None: b['tex'][k]=-1
                else: b['tex'][k],b['tw'][k],b['th'][k]=put(im)
            s.local.append(xform(p['tr']))
        for (nm,fc,key),img in s.variants.items(): s.vo[(nm,FC.index(fc),key)]=put(img)
        s.atlas=np.concatenate(at);return s
    def pack(s,pose,world=np.eye(4),aoff=0):
        B={}
        for n in s.order:
            par,pv=s.bones[n];q=pose.get(n)
            if q: R=rot_matrix(*q.get('r',(0,0,0)))@np.diag(np.ones(3)*np.asarray(q.get('s',1.0),float)); m=M4(R,pv-R@pv+np.asarray(q.get('t',(0,0,0)),float))
            else: m=np.eye(4)
            B[n]=(B[par] if par else world)@m
        out=s.base.copy();hide=pose.get('hide',());post=pose.get('post')
        for i,p in enumerate(s.parts):
            m=B[p['bone']]@s.local[i];b=out[i]
            if p['bone'] in hide: b['tex'][:]=-1;
            f,t=b['f'],b['t'];
            if p['bone'] in hide: m=M4(np.eye(3)*1e-3,(0,-9999,0))
            if post is not None: m=post(i,p,m)
            b['M']=m[:3].ravel();b['I']=np.linalg.inv(m)[:3].ravel()
            cn=(m@np.append((f+t)/2,1))[:3];cs=np.array([[x,y,z,1] for x in (f[0],t[0]) for y in (f[1],t[1]) for z in (f[2],t[2])])@m.T
            b['c']=cn;b['r']=np.sqrt(((cs[:,:3]-cn)**2).sum(1)).max()+1e-3
        for nm,key in pose.get('tex',{}).items():
            i=s.names[nm]
            for (n2,fc,k2),(o,w,h) in s.vo.items():
                if n2==nm and k2==key: out[i]['tex'][fc]=o;out[i]['tw'][fc]=w;out[i]['th'][fc]=h
        t=out['tex'];t[t>=0]+=aoff
        return out
def look(cam,tgt,roll=0):
    cam=np.asarray(cam,float);f=np.asarray(tgt,float)-cam;f/=np.linalg.norm(f);r=np.cross(f,(0,1,0));r/=np.linalg.norm(r);u=np.cross(r,f)
    if roll: a=math.radians(roll);r,u=r*math.cos(a)+u*math.sin(a),u*math.cos(a)-r*math.sin(a)
    return r,u,f
DEF=dict(sun=(-.45,.85,.6),sunc=(1.55,1.42,1.25),skyt='#4f8fe8',skyb='#bfe0ff',amb=(.55,.62,.8),ambg=(.36,.32,.34),fog='#bfe0ff',fogd=0,fogh=0,fogy=0,rim=(.7,.35,-.7),rimc=(.5,.55,.8),transparent=0,zmin=0,zmax=0,spp=2,ao=1,aor=7,vol=0,volk=.0003,sunsize=0,time=0,stars=0,partamb=1.0,fov=30,cx=0,cy=0)
def render(world,actors,cam,tgt,W,H,roll=0,points=(),**kw):
    """world: World|None; actors: [(rig,pose,matrix)] -> linear HDR rgb, alpha, depth, ids"""
    k=dict(DEF);
    if world is not None: k.update(world.env)
    k.update(kw);s=Scene();keep=[]
    def ptr(a): a=np.ascontiguousarray(a);keep.append(a);return a.ctypes.data
    if world is not None:
        s.nx,s.ny,s.nz=world.nx,world.ny,world.nz;s.grid=ptr(world.flat());s.light=ptr(world.light) if world.light is not None else None;s.sky=ptr(world.sky) if world.sky is not None else None
        s.btex=ptr(world.btex);s.emis=ptr(world.emis);s.flags=ptr(world.flags)
        if not k['zmax']: k['zmax']=world.nz
    if actors:
        ps=[];gs=[];at=[];off=0;n=0
        for a in actors:
            rig,pose,m=a;q=rig.pack(pose,m,off);at.append(rig.atlas);off+=len(rig.atlas);vis=q['r']>.02
            c=(q['c'][vis].min(0)+q['c'][vis].max(0))/2;r=(np.linalg.norm(q['c'][vis]-c,axis=1)+q['r'][vis]).max();g=np.zeros(1,GRP);g['c']=c;g['r']=r;g['a']=n;g['b']=n+len(q);n+=len(q);ps.append(q);gs.append(g)
        ps=np.concatenate(ps);gs=np.concatenate(gs);s.nparts=len(ps);s.parts=ptr(ps);s.ngrps=len(gs);s.grps=ptr(gs);s.atlas=ptr(np.concatenate(at))
    r,u,f=look(cam,tgt,roll)
    for nm,v in dict(cam=cam,right=r,up=u,fwd=f).items(): setattr(s,nm,(F*3)(*map(float,v)))
    for nm in ('sun','sunc','skyt','skyb','amb','ambg','fog','rim','rimc'): setattr(s,nm,(F*3)(*lin(k[nm])))
    for nm in ('fov','cx','cy','fogd','fogh','fogy','zmin','zmax','aor','volk','sunsize','time','partamb'): setattr(s,nm,float(k[nm]))
    for nm in ('transparent','spp','ao','vol','stars'): setattr(s,nm,int(k[nm]))
    if len(points): pl=np.asarray(points,'f4').reshape(-1,8);s.npl=len(pl);s.pl=ptr(pl)
    out=np.zeros((H,W,4),'f4');dp=np.zeros((H,W),'f4');ids=np.zeros((H,W),'i4')
    L.vox_render(C.byref(s),W,H,P(out.ctypes.data),P(dp.ctypes.data),P(ids.ctypes.data))
    return out,dp,ids
def tone(x,exp=1.0,sat=1.08,cont=1.04):
    x=np.maximum(x*exp,0); y=np.where(x<.6,x,.6+(1-np.exp(-(x-.6)*1.6))*.42)
    g=y.mean(-1,keepdims=True);y=np.clip(g+(y-g)*sat,0,1)**(1/2.2);return np.clip((y-.5)*cont+.5,0,1)
def bloom(img,th=.95,k=.55,sizes=(6,18,48)):
    h,w=img.shape[:2];s=cv2.resize(np.maximum(img-th,0),(w//4,h//4),interpolation=cv2.INTER_AREA);s=np.minimum(s,6);a=sum(cv2.GaussianBlur(s,(0,0),z/4*max(1,h/720)) for z in sizes)/len(sizes)
    return img+cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR)*k*3
def sprite(rig,pose,yaw,W=720,H=720,ppu=11,cy=18,pitch=9,outline=5,ocol='#1b1024',fov=16,**kw):
    """Character frame: uint8 RGBA with an FNF-style outline. Scale is ppu pixels per unit."""
    dist=H/ppu/2/math.tan(math.radians(fov/2)); a=math.radians(pitch); cam=(0,cy+dist*math.sin(a),dist*math.cos(a))
    m=M4(rot_matrix(0,yaw,0)); k=dict(transparent=1,spp=3,sun=(-.4,.8,.75),sunc=(.95,.9,.82),amb=(.62,.66,.8),ambg=(.40,.36,.44),rim=(.8,.4,-.6),rimc=(.55,.6,.9));k.update(kw)
    out,dp,ids=render(None,[(rig,pose,m)],cam,(0,cy,0),W,H,fov=fov,**k)
    return toon(out,dp,ids,outline,ocol)
def toon(out,dp,ids,outline=5,ocol='#1b1024',inner=True):
    a=np.clip(out[...,3:4],0,1);rgb=out[...,:3]/np.maximum(a,1e-4); g=bloom(rgb*a,1.0,.25); rgb=tone(np.where(a>.01,np.maximum(rgb,0)+ (g-rgb*a),0),1.0,1.12,1.06)
    al=a[...,0];oc=hexc(ocol)
    if inner:
        d=np.where(al>.5,dp,np.nan);e=np.zeros_like(al)
        for ax in (0,1):
            dd=np.abs(np.diff(d,axis=ax));dd=np.nan_to_num(dd,nan=0);j=(dd>2.6)&(np.diff(ids,axis=ax)!=0)
            if ax==0: e[:-1]=np.maximum(e[:-1],j)
            else: e[:,:-1]=np.maximum(e[:,:-1],j)
        e=cv2.GaussianBlur(cv2.dilate(e.astype('f4'),np.ones((2,2))),(3,3),0)*.8;rgb=rgb*(1-e[...,None])+oc*e[...,None]
    if outline:
        ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*outline+1,)*2);o=cv2.GaussianBlur(cv2.dilate(al.astype('f4'),ker),(0,0),.8);o=np.clip(o*1.3-.15,0,1);A=al+o*(1-al);col=(rgb*al[...,None]+oc*(o*(1-al))[...,None])/np.maximum(A,1e-4)[...,None]
    else: A=al;col=rgb
    return (np.dstack([np.clip(col,0,1),A])*255+.5).astype('u1')
def trim(im):
    ys=np.where(im[...,3].max(1)>8)[0];xs=np.where(im[...,3].max(0)>8)[0]
    if len(ys)==0: return im[:1,:1],(0,0)
    y0,y1,x0,x1=max(ys[0]-1,0),ys[-1]+2,max(xs[0]-1,0),xs[-1]+2;return im[y0:y1,x0:x1],(x0,y0)
def atlas(frames,path,maxw=4096,pad=2):
    """frames: [(name,RGBA)], all the same logical size -> Sparrow png+xml. Deduplicates."""
    items=[];seen={};H0=0
    for n,im in frames:
        h,w=im.shape[:2];key=hash(im.tobytes());
        if key in seen: items.append((n,seen[key],(w,h)));continue
        t,o=trim(im);seen[key]={'im':t,'o':o};items.append((n,seen[key],(w,h)))
    u=sorted(seen.values(),key=lambda q:-q['im'].shape[0]); area=sum((q['im'].shape[0]+pad)*(q['im'].shape[1]+pad) for q in u); best=None
    mw=max(q['im'].shape[1] for q in u)+pad
    for W in [w for w in (256,512,768,1024,1536,2048,3072,4096) if w>=mw and w<=maxw]:
        x=y=rh=0;pos=[]
        for q in u:
            h,w=q['im'].shape[:2]
            if x+w+pad>W: y+=rh;x=rh=0
            pos.append((x,y));x+=w+pad;rh=max(rh,h+pad)
        H=y+rh
        if best is None or max(W,H)<max(best[0],best[1]) : best=(W,H,pos)
    W,H,pos=best;sheet=np.zeros((H,W,4),'u1')
    for q,(x,y) in zip(u,pos): h,w=q['im'].shape[:2];sheet[y:y+h,x:x+w]=q['im'];q['p']=(x,y)
    os.makedirs(os.path.dirname(path),exist_ok=True);save(path+'.png',sheet)
    b=os.path.basename(path);o=['<?xml version="1.0" encoding="utf-8"?>',f'<TextureAtlas imagePath="{b}.png" width="{W}" height="{H}">']
    for n,q,(fw,fh) in items: h,w=q['im'].shape[:2];x,y=q['p'];ox,oy=q['o'];o.append(f'  <SubTexture name="{n}" x="{x}" y="{y}" width="{w}" height="{h}" frameX="{-ox}" frameY="{-oy}" frameWidth="{fw}" frameHeight="{fh}"/>')
    open(path+'.xml','w').write('\n'.join(o+['</TextureAtlas>\n']));return W,H
def save(path,im):
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True);im=np.asarray(im)
    if im.dtype!=np.uint8: im=(np.clip(im,0,1)*255+.5).astype('u1')
    cv2.imwrite(path,cv2.cvtColor(im,cv2.COLOR_RGBA2BGRA if im.shape[-1]==4 else cv2.COLOR_RGB2BGR),[cv2.IMWRITE_PNG_COMPRESSION,7])
