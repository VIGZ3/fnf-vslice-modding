"""Mini DAW in code: alias-free oscillators, filters, formant voices, drums, buses, sidechain and mastering."""
import numpy as np, math, subprocess, os, re
from numba import njit
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100
N={'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}
def midi(s):
    m=re.match(r'([a-g])([#b]?)(-?\d)',s);return 12*(int(m[3])+1)+N[m[1]]+{'#':1,'b':-1,'':0}[m[2]]
def hz(m): return 440*2**((np.asarray(m,float)-69)/12)
@njit(cache=True,fastmath=True)
def _saw(f,ph,pw,mode):
    n=len(f);o=np.empty(n);p=ph
    for i in range(n):
        dt=f[i]/44100.0;p+=dt
        if p>=1:p-=1.0
        v=2*p-1
        if p<dt: t=p/dt; v-=t+t-t*t-1
        elif p>1-dt: t=(p-1)/dt; v-=t*t+t+t+1
        if mode==1:
            q=p+pw
            if q>=1:q-=1.0
            w=2*q-1
            if q<dt: t=q/dt; w-=t+t-t*t-1
            elif q>1-dt: t=(q-1)/dt; w-=t*t+t+t+1
            v=v-w
        o[i]=v
    return o
def saw(f,ph=0.): return _saw(np.ascontiguousarray(f,dtype=float),ph,.5,0)
def pulse(f,pw=.5,ph=0.): return _saw(np.ascontiguousarray(f,dtype=float),ph,pw,1)
def sine(f,ph=0.): return np.sin(2*np.pi*(np.cumsum(f)/SR+ph))
def tri(f): return 2/np.pi*np.arcsin(np.sin(2*np.pi*np.cumsum(f)/SR))
@njit(cache=True,fastmath=True)
def svf(x,fc,q,mode):
    n=len(x);o=np.empty(n);a=0.0;b=0.0;k=1/q
    for i in range(n):
        g=math.tan(math.pi*min(max(fc[i],20.),19000.)/44100.0);h=1/(1+g*(g+k));v3=x[i]-b;v1=h*(a+g*v3);v2=b+g*v1;a=2*v1-a;b=2*v2-b
        o[i]=v2 if mode==0 else v1*k if mode==1 else x[i]-k*v1-v2
    return o
def lp(x,fc,q=.8): return svf(x,np.broadcast_to(np.asarray(fc,float),x.shape).copy(),q,0)
def bp(x,fc,q=2.): return svf(x,np.broadcast_to(np.asarray(fc,float),x.shape).copy(),q,1)
def hp(x,fc,q=.8): return svf(x,np.broadcast_to(np.asarray(fc,float),x.shape).copy(),q,2)
def env(n,a=.005,d=.1,s=.7,r=.05,gate=None):
    """n total samples; gate = seconds until release"""
    t=np.arange(n)/SR;g=n/SR-r if gate is None else gate
    e=np.where(t<a,t/max(a,1e-5),s+(1-s)*np.exp(-(t-a)/max(d,1e-4)*2.5));lv=np.interp(g,t,e);return np.where(t<g,e,lv*np.exp(-(t-g)/max(r,1e-4)*4))*np.clip((n-np.arange(n))/64,0,1)
def T(sec): return np.arange(max(int(sec*SR),1))/SR
RN=np.random.default_rng(1)
def noise(n): return RN.uniform(-1,1,n)
def st(x,w=.0): return np.stack([x,x],1)
def pan(x,p): 
    if x.ndim==1: x=st(x)
    a=(p+1)*math.pi/4;return x*np.array([math.cos(a),math.sin(a)])*1.414
# ---- instruments: f(midi,dur_sec,vel) -> mono/stereo
def supersaw(m,d,v=1,n=7,det=.16,cut=6500,ce=2500,rel=.18,a=.004,s=.8):
    k=int((d+rel)*SR);t=np.arange(k)/SR;L=np.zeros(k);R=np.zeros(k);rg=np.random.default_rng(int(m*7+d*100))
    for i in range(n):
        x=(i-(n-1)/2)/((n-1)/2) if n>1 else 0;o=saw(np.full(k,hz(m+x*det)),rg.random());p=(x*.8+1)/2;L+=o*(1-p);R+=o*p
    fc=cut*.35+(cut*.65+ce)*np.exp(-t*7);e=env(k,a,.25,s,rel,d)*v/n**.6
    return np.stack([lp(L,fc),lp(R,fc)],1)*e[:,None]
def pluck(m,d,v=1,cut=5200,dec=9,rel=.25,wave='saw'):
    k=int((min(d,.5)+rel)*SR);t=np.arange(k)/SR;f=np.full(k,hz(m));x=(saw(f)+.6*pulse(f*1.004,.3)) if wave=='saw' else pulse(f,.25)
    return lp(x,250+cut*np.exp(-t*dec),1.6)*env(k,.002,.3,.25,rel,min(d,.5))*v*.55
def bell(m,d,v=1,ratio=3.5,idx=3.2,dec=2.6):
    k=int((d+1.1)*SR);t=np.arange(k)/SR;f=hz(m);x=np.sin(2*np.pi*f*t+idx*np.exp(-t*5)*np.sin(2*np.pi*f*ratio*t))+.35*np.sin(2*np.pi*f*2.005*t+1.2*np.exp(-t*8)*np.sin(2*np.pi*f*5.4*t));return x*np.exp(-t*dec)*np.clip(t/.002,0,1)*np.clip((k-np.arange(k))/2000,0,1)*v*.5
def marimba(m,d,v=1):
    k=int(.6*SR);t=np.arange(k)/SR;f=hz(m);return (np.sin(2*np.pi*f*t)*np.exp(-t*8)+.45*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*22)+.15*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*50)+.12*noise(k)*np.exp(-t*260))*v*.7
def chip(m,d,v=1,pw=.25,vib=5.5,rel=.05):
    k=int((d+rel)*SR);t=np.arange(k)/SR;f=hz(m+.22*np.sin(2*np.pi*vib*t)*np.clip((t-.12)*5,0,1));return pulse(f,pw)*env(k,.002,.2,.65,rel,d)*v*.42
def lead(m,d,v=1,prev=None,cut=5200):
    k=int((d+.12)*SR);t=np.arange(k)/SR;g=0 if prev is None else (prev-m)*np.exp(-t*45);f=hz(m+g+.18*np.sin(2*np.pi*5.6*t)*np.clip((t-.15)*4,0,1));x=saw(f)+saw(f*1.006,.3)+.6*pulse(f*.5,.5);x=np.tanh(lp(x,1200+cut*np.exp(-t*3),1.1)*1.2);return x*env(k,.004,.3,.8,.12,d)*v*.42
def fmbass(m,d,v=1,idx=3.,r=1.,cut=2600):
    k=int((d+.05)*SR);t=np.arange(k)/SR;f=hz(m);x=np.sin(2*np.pi*f*t+idx*np.exp(-t*9)*np.sin(2*np.pi*f*r*t+.4*np.sin(2*np.pi*f*t)));x=np.tanh(x*1.7)*.75+.55*np.sin(2*np.pi*f*t);return lp(x,cut)*env(k,.003,.25,.7,.05,d)*v*.8
def reese(m,d,v=1,cut=700,mov=1.7,drive=2.2,lfo=0,q=1.2):
    k=int((d+.06)*SR);t=np.arange(k)/SR;f=np.full(k,hz(m));x=saw(f*.993)+saw(f*1.007,.37)+saw(f*1.0,.7)*.7;c=cut*(1+.6*np.sin(2*np.pi*mov*t))
    if lfo: c=cut*(.35+2.6*(.5-.5*np.cos(2*np.pi*lfo*t))**1.5)
    y=np.tanh(lp(x,c,q)*drive);sub=np.sin(2*np.pi*hz(m)*t);e=env(k,.004,.4,.9,.06,d)*v;y=hp(y,110);L=y+.25*bp(np.roll(x,31),c*1.7,2);R=y+.25*bp(np.roll(x,67),c*1.55,2);return np.stack([L*.42+sub*.5,R*.42+sub*.5],1)*e[:,None]
def growl(m,d,v=1,lfo=8.,hi=2600):
    k=int((d+.05)*SR);t=np.arange(k)/SR;f=hz(m);w=(.5-.5*np.cos(2*np.pi*lfo*t));x=np.sin(2*np.pi*f*t+(1+5*w)*np.sin(2*np.pi*f*2*t+(2*w)*np.sin(2*np.pi*f*t)));x=np.tanh(x*2.5);y=bp(x,300+hi*w,1.4)*1.5+bp(x,900+hi*1.6*w,2.5)+.4*x;y=np.tanh(y*1.4);return (hp(y,90)*.55+.55*np.sin(2*np.pi*f*t))*env(k,.003,.3,.9,.05,d)*v
def gtr(m,d,v=1,mute=False,drive=9):
    k=int((d+(.03 if mute else .12))*SR);t=np.arange(k)/SR;x=0
    for iv,a in ((0,1),(7,.8),(12,.55)):
        for dt in(-.05,.04): x=x+a*saw(np.full(k,hz(m+iv+dt)),abs(dt)*7)
    x=x*(np.exp(-t*(16 if mute else 1.2)));x=lp(x,1500 if mute else 5200);x=np.tanh(x*drive);x=hp(x,110);x=lp(lp(x,4300,.7),5200,.6)+.5*bp(x,1700,1.2);e=env(k,.002,.5,.95,.03 if mute else .12,d);return x*e*v*.32
def pad(m,d,v=1,cut=1800,a=.5,rel=.9): return supersaw(m,d,v,7,.22,cut,200,rel,a,.95)
def strings(m,d,v=1,a=.06,rel=.22,cut=4200):
    k=int((d+rel)*SR);t=np.arange(k)/SR;L=np.zeros(k);R=np.zeros(k);rg=np.random.default_rng(int(m*13+d*50))
    for i in range(6):
        vb=.1*np.sin(2*np.pi*(5+rg.random())*t+rg.random()*6);o=saw(hz(m+rg.uniform(-.09,.09)+vb),rg.random());p=rg.random();L+=o*(1-p);R+=o*p
    e=env(k,a,.4,.85,rel,d)*v*.3;return np.stack([hp(lp(L,cut),180),hp(lp(R,cut),180)],1)*e[:,None]
def brass(m,d,v=1,rel=.1):
    k=int((d+rel)*SR);t=np.arange(k)/SR;f=np.full(k,hz(m))*(1-.03*np.exp(-t*40));x=saw(f)+saw(f*1.004,.4)+saw(f*.5,.2)*.6;c=500+5200*np.clip(t/.05,0,1)*np.exp(-t*2.2);return np.tanh(lp(x,c,1.1)*1.3)*env(k,.02,.3,.8,rel,d)*v*.42
def organ(m,d,v=1):
    k=int((d+.06)*SR);t=np.arange(k)/SR;f=hz(m);x=sum(a*np.sin(2*np.pi*f*h*t+h) for h,a in((.5,.5),(1,1),(2,.7),(3,.45),(4,.3),(6,.2),(8,.15)));return np.tanh(x*.6)*env(k,.005,.1,.95,.06,d)*v*.4
def mbox(m,d,v=1):
    k=int(1.9*SR);t=np.arange(k)/SR;f=hz(m);return (np.sin(2*np.pi*f*t)*np.exp(-t*2.8)+.35*np.sin(2*np.pi*f*4.07*t)*np.exp(-t*7)+.2*np.sin(2*np.pi*f*7.1*t)*np.exp(-t*14)+.04*noise(k)*np.exp(-t*90))*v*.5
# ---- voices
VOW={'A':(800,1200,2600,3500),'E':(480,1900,2600,3500),'I':(310,2250,3000,3700),'O':(480,850,2500,3400),'U':(340,720,2350,3300)}
@njit(cache=True,fastmath=True)
def _form(x,F,B,A):
    n=len(x);o=np.zeros(n)
    for j in range(F.shape[0]):
        y1=0.0;y2=0.0
        for i in range(n):
            r=math.exp(-math.pi*B[j]/44100.0);c=2*r*math.cos(2*math.pi*F[j,i]/44100.0);y=x[i]*(1-r)*(1.6)+c*y1-r*r*y2;y2=y1;y1=y;o[i]+=y*A[j]
    return o
def sing(m,d,vow='A',v=1,shift=1.0,src='saw',breath=.05,vib=.32,vr=5.8,scoop=1.2,prev=None,drive=1.,layers=((0,1.),),rough=0.,rel=.06,bite=1.):
    k=int((d+rel)*SR);t=np.arange(k)/SR;y=np.zeros(k);F0=VOW['U'];F1=VOW[vow]
    for iv,am in layers:
        g=(-scoop*np.exp(-t*38)) if prev is None else (prev-m)*np.exp(-t*55);mm=m+iv+g+vib*np.sin(2*np.pi*vr*t)*np.clip((t-.14)*5,0,1);f=hz(mm)
        if rough: f=f*(1+rough*np.interp(t,np.linspace(0,max(t[-1],.01),max(int(t[-1]*90),3)),RN.uniform(-1,1,max(int(t[-1]*90),3))))
        g0=saw(f) if src=='saw' else (pulse(f,.22)*.8+.25*np.sin(2*np.pi*np.cumsum(f)/SR)) if src=='pulse' else (saw(f)*.6+pulse(f*.5,.3)*.55)
        g0=lp(g0,5200)+breath*hp(noise(k),1800)*(1+2.*np.exp(-t*40));gl=np.clip(t/.055,0,1);gl=gl*gl*(3-2*gl)
        FF=np.stack([(a*(1-gl)+b*gl)*shift for a,b in zip(F0,F1)]);y+=am*(_form(g0,FF,np.array([90.,110,170,250])*shift,np.array([1.,.75*bite,.42*bite,.2*bite]))+.10*g0)
    y=np.tanh(y*1.6*drive)/max(drive**.35,1);e=env(k,.008,.22,.82,rel,d);return y*e*v*.62
VOICE={
 'bright':dict(shift=1.24,src='pulse',breath=.05,vib=.38,vr=6.2,scoop=1.6,bite=1.25),
 'warm':dict(shift=1.08,src='saw',breath=.10,vib=.3,vr=5.6,scoop=2.2,drive=1.7,rough=.004,bite=1.1),
 'deep':dict(shift=.84,src='mix',breath=.06,vib=.26,vr=4.8,scoop=2.6,drive=2.0,layers=((0,1.),(-12,.55)),bite=1.0),
 'dark':dict(shift=.92,src='mix',breath=.16,vib=.5,vr=5.1,scoop=3.0,drive=2.4,layers=((0,.9),(-12,.6),(.12,.5),(7,.16)),rough=.008,rel=.14,bite=1.3),
}
def choir(m,d,vow='A',v=1,rel=.5):
    o=0
    for i,(dt,p,sh) in enumerate(((-.08,-.7,.95),(.06,.6,1.05),(.0,0.,1.),(.1,-.3,1.12),(-.05,.35,.9))): 
        x=sing(m+dt,d,vow,1,shift=sh,src='saw',breath=.12,vib=.22,vr=4.6+i*.3,scoop=.4,rel=rel);k=len(x);x=x*np.clip(np.arange(k)/SR/.12,0,1);o=o+pan(x,p)
    return o*v*.3
# ---- drums
def kick(v=1,f0=52,punch=1.,dec=7.,dist=1.6):
    k=int(.42*SR);t=np.arange(k)/SR;f=f0+190*punch*np.exp(-t*34)+900*punch*np.exp(-t*190);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*dec);x=np.tanh(x*dist)+.25*hp(noise(k),2500)*np.exp(-t*320);return x*np.clip((k-np.arange(k))/800,0,1)*v*.95
def snare(v=1,f=192,dec=15,tone=.7,br=1.):
    k=int(.34*SR);t=np.arange(k)/SR;n=noise(k);x=tone*np.sin(2*np.pi*np.cumsum(f+130*np.exp(-t*70))/SR)*np.exp(-t*24)+br*(bp(n,2100,.7)*1.4+hp(n,5200)*.55)*np.exp(-t*dec);return np.tanh(x*1.9)*v*.62
def clap(v=1):
    k=int(.3*SR);t=np.arange(k)/SR;n=bp(noise(k),1500,1.1)*2;e=sum(np.where(t>=o,np.exp(-(t-o)*(120 if i<3 else 17)),0) for i,o in enumerate((0,.011,.022,.031)));return n*e*v*.42
def hat(v=1,dec=60,f=7800): k=int(min(6/dec,.6)*SR)+400;t=np.arange(k)/SR;return hp(noise(k)*.7+.3*np.sign(np.sin(2*np.pi*5321*t)*np.sin(2*np.pi*8171*t)),f)*np.exp(-t*dec)*v*.34
def ohat(v=1): return hat(v,13,6800)
def ride(v=1): 
    k=int(.7*SR);t=np.arange(k)/SR;x=sum(np.sin(2*np.pi*f*t+f) for f in(3121,4177,5233,6890,8231))*.12;return (x+hp(noise(k),8000)*.2)*np.exp(-t*7)*v*.3
def crash(v=1,dec=2.4): k=int(2.2*SR);n=np.stack([noise(k),noise(k)],1);t=np.arange(k)/SR;x=np.stack([hp(n[:,c],3800)+.4*bp(n[:,c],6200,2) for c in(0,1)],1);return x*np.exp(-t*dec)[:,None]*v*.3
def tom(v=1,f=110): k=int(.4*SR);t=np.arange(k)/SR;return np.tanh(np.sin(2*np.pi*np.cumsum(f+f*.9*np.exp(-t*22))/SR)*np.exp(-t*9)*1.7)*v*.7
def shaker(v=1): k=int(.09*SR);t=np.arange(k)/SR;return hp(noise(k),6000)*np.sin(np.pi*np.clip(t/.09,0,1))**2*v*.2
def impact(v=1): k=int(2.4*SR);t=np.arange(k)/SR;x=np.sin(2*np.pi*np.cumsum(38+70*np.exp(-t*9))/SR)*np.exp(-t*2.2)+.5*lp(noise(k),900*np.exp(-t*3)+60)*np.exp(-t*2.5);return np.tanh(x*1.8)*v*.8
def riser(d,v=1,up=True):
    k=int(d*SR);u=np.arange(k)/k;u2=u if up else 1-u;n=noise(k);x=bp(n,300+8500*u2**2,1.6)*1.4+.35*saw(110*2**(u2*3))*u2;a=u2**1.7;y=x*a*v*.32;return np.stack([y*(1+.4*np.sin(u*60)),y*(1-.4*np.sin(u*60))],1)
def anvil(v=1,m=84):
    k=int(.7*SR);t=np.arange(k)/SR;f=hz(m);return sum(a*np.sin(2*np.pi*f*r*t+r)*np.exp(-t*q) for r,a,q in((1,.6,7),(1.51,.5,9),(2.76,.45,14),(4.07,.3,20),(5.4,.25,30)))*v*.35
# ---- mixing
class Track:
    def __init__(s,n,gain=1.,pan=0.,rev=0.,dly=0.,duck=0.,eq=None): s.b=np.zeros((n,2));s.g=gain;s.p=pan;s.rev=rev;s.dly=dly;s.duck=duck;s.eq=eq
    def put(s,t,x,v=1.,p=None):
        i=int(round(t*SR));
        if i>=len(s.b) : return
        if x.ndim==1: x=st(x)
        q=s.p if p is None else p
        if q: a=(q+1)*math.pi/4;x=x*np.array([math.cos(a)*1.414,math.sin(a)*1.414])
        if i<0: x=x[-i:];i=0
        e=min(i+len(x),len(s.b));s.b[i:e]+=x[:e-i]*v
def reverb_ir(sec=2.,dark=5200,seed=3):
    rg=np.random.default_rng(seed);k=int(sec*SR);t=np.arange(k)/SR;ir=rg.normal(0,1,(k,2))*np.exp(-t*6.2/sec)[:,None];ir[:int(.012*SR)]*=.0
    for c in(0,1): ir[:,c]=hp(lp(ir[:,c],dark*np.exp(-t*1.4)+500),220)
    for d,a in((.013,.5),(.021,.4),(.034,.33),(.047,.25)): ir[int(d*SR),0]+=a*14;ir[int((d+.004)*SR),1]+=a*14
    return ir/np.sqrt((ir**2).sum(0))
def delay(x,sec,fb=.38,n=5,dark=3800):
    o=np.zeros_like(x);d=int(sec*SR);y=x
    for i in range(n):
        y=y[:,::-1]*fb if i else y*.6;y=sosfilt(butter(1,dark,'low',fs=SR,output='sos'),y,axis=0);s=d*(i+1)
        if s>=len(x):break
        o[s:]+=y[:len(x)-s]
    return o
class Mix:
    def __init__(s,sec,bpm,rev=1.8): s.n=int(sec*SR);s.bpm=bpm;s.tr={};s.kicks=[];s.rs=rev
    def track(s,name,**k): s.tr[name]=Track(s.n,**k);return s.tr[name]
    def duckenv(s,dep,rel=.16):
        e=np.ones(s.n);k=int(rel*2.2*SR);c=1-np.exp(-np.arange(k)/SR/rel*2.6)*1.0;c=np.clip(c,0,1)
        for t in s.kicks:
            i=int(t*SR);j=min(i+k,s.n)
            if i<s.n: e[i:j]=np.minimum(e[i:j],c[:j-i])
        return 1-dep*(1-e)
    def bus(s,names=None,duck=True):
        o=np.zeros((s.n,2));rv=np.zeros((s.n,2));dl=np.zeros((s.n,2))
        for n,t in s.tr.items():
            if names and n not in names: continue
            x=t.b
            if t.eq:
                for typ,f in t.eq: x=sosfilt(butter(2,f,{'hp':'high','lp':'low'}[typ],fs=SR,output='sos'),x,axis=0)
            x=x*t.g
            if t.duck: x=x*s.duckenv(t.duck)[:,None]
            o+=x;rv+=x*t.rev;dl+=x*t.dly
        if dl.any(): D=delay(dl,60/s.bpm*.75);o+=D;rv+=D*.3
        if rv.any(): ir=reverb_ir(s.rs);o+=np.stack([fftconvolve(rv[:,c],ir[:,c])[:s.n] for c in(0,1)],1)*.55
        return o
def master(x,target=-10.5,ceil=.93,glue=True):
    x=sosfilt(butter(2,32,'high',fs=SR,output='sos'),x,axis=0)
    lo=sosfilt(butter(1,75,'low',fs=SR,output='sos'),x,axis=0);hi=sosfilt(butter(1,2600,'high',fs=SR,output='sos'),x,axis=0);air=sosfilt(butter(1,8000,'high',fs=SR,output='sos'),x,axis=0)
    x=x-.32*lo+.95*hi+.5*air
    r=np.sqrt((x**2).mean());k=int(.4*SR);p=np.sqrt(np.convolve((x**2).mean(1),np.ones(k)/k,'same'));loud=np.percentile(p,90);x=x*(10**(target/20)/max(loud,1e-6))
    if glue:
        l=np.abs(x).max(1);l=np.maximum.reduceat(l,np.arange(0,len(l),64));g=np.empty(len(l));e=0.
        g=_comp(l);x=x*np.interp(np.arange(len(x)),np.arange(len(l))*64,g)[:,None]
    y=np.tanh(x*1.02/ceil)*ceil;return y
@njit(cache=True)
def _comp(l):
    e=0.;g=np.empty(len(l))
    for i in range(len(l)):
        a=.35 if l[i]>e else .012;e+=a*(l[i]-e);th=.5;g[i]=1. if e<th else (th*(e/th)**.42)/e
    return g
def write(path,x,q=6,peak=None):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    if peak: x=x*(peak/max(np.abs(x).max(),1e-6))
    x=np.clip(x,-1,1).astype('f4');ch=1 if x.ndim==1 else 2
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac',str(ch),'-i','-','-c:a','libvorbis','-q:a',str(q),'-ar','44100',path],input=x.tobytes(),check=True)
def seq(s):
    """'a4/2 e5 -/4 (a4 c5 e5)/8' -> [(step,dur,[midi..]|None)]"""
    o=[];p=0
    for tk in re.findall(r'\([^)]*\)(?:/\d+)?|\S+',s):
        b,_,d=tk.partition('/') if not tk.startswith('(') else (tk[:tk.index(')')+1],'',tk[tk.index(')')+2:]);d=int(d or 1)
        if b=='|': continue
        if b!='-': o.append((p,d,[midi(q) for q in b.strip('()').split()]))
        p+=d
    return o,p
