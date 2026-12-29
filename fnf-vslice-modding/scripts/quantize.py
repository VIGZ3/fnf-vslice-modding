"""RGBA PNG -> 256-color PNG with transparency (k-means on premultiplied color). Usage: quantize.py file.png..."""
import sys,os,cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
def quantize(p,k=256,minkb=250):
    if os.path.getsize(p)<minkb*1024: return 0,0,0
    im=np.array(Image.open(p).convert('RGBA'));a0=os.path.getsize(p);h,w=im.shape[:2];f=im.reshape(-1,4);u32=f.view('u4').ravel();u,inv,cnt=np.unique(u32,return_inverse=True,return_counts=True);c=u.view('u1').reshape(-1,4).astype('f4');al=c[:,3:]/255;q=np.concatenate([c[:,:3]*al,c[:,3:]*1.2],1)
    rg=np.random.default_rng(1);vis=c[:,3]>0;pr=np.where(vis,cnt**.6,0);pr=pr/pr.sum();n=min(60000,int(vis.sum()*4)+1000);s=q[rg.choice(len(q),n,p=pr)].astype('f4');cv2.setRNGSeed(3)
    _,_,ce=cv2.kmeans(s,min(k-1,len(np.unique(s,axis=0))),None,(3,24,.3),1,cv2.KMEANS_PP_CENTERS);ce=np.vstack([np.zeros((1,4),'f4'),ce]);ix=np.empty(len(q),'i4');n2=(ce**2).sum(1)
    for i in range(0,len(q),65536): b=q[i:i+65536];ix[i:i+65536]=(n2-2*b@ce.T).argmin(1)
    ix[~vis]=0;A=np.clip(ce[:,3]/1.2,0,255);rgb=np.clip(ce[:,:3]/np.maximum(A/255,1e-3)[:,None],0,255);err=np.sqrt(((q-ce[ix])**2)[:,:3].sum(1)@cnt/max(cnt[vis].sum(),1))
    o=Image.fromarray(ix[inv].reshape(h,w).astype('u1'),'P');o.putpalette(rgb.round().astype('u1').tobytes());o.save(p,transparency=A.round().astype('u1').tobytes());return a0,os.path.getsize(p),err
if __name__=='__main__':
    T=[0,0]
    with ProcessPoolExecutor(2) as ex:
        for p,(a,b,e) in zip(sys.argv[1:],ex.map(quantize,sys.argv[1:])):
            if a: T[0]+=a;T[1]+=b;print(f'{a//1024:6d} -> {b//1024:5d} KB  err {e:.1f}  {os.path.basename(os.path.dirname(p))}/{os.path.basename(p)}')
    print(T[0]//1024,'->',T[1]//1024,'KB')
