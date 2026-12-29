// Voxel ray tracer + textured boxes (3dixel format)
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define S 16.0f
typedef struct{float x,y,z;}V;
static inline V v3(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v3(a.x*s,a.y*s,a.z*s);}
static inline V mulv(V a,V b){return v3(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return v3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline V norm(V a){float l=sqrtf(dot(a,a));return mul(a,1.f/(l>1e-9f?l:1));}
static inline V mixv(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
typedef struct{ // everything aligned to 4 bytes
  float M[12],I[12],f[3],t[3],c[3],r; int tex[6],tw[6],th[6]; int dbl,grp; } Part;
typedef struct{ float c[3],r; int a,b; } Grp;
typedef struct{
  int nx,ny,nz; const uint8_t*grid; const float*light; const float*sky; const uint8_t*btex; const float*emis; const uint8_t*flags;
  int nparts; const Part*parts; int ngrps; const Grp*grps; const float*atlas; // RGBA float, a: 0 empty,1 normal,2 unlit
  float cam[3],right[3],up[3],fwd[3]; float fov; float cx,cy; // projection offset
  float sun[3],sunc[3],skyt[3],skyb[3],amb[3],ambg[3],fog[3]; float fogd,fogh,fogy;
  float rim[3],rimc[3];
  int npl; const float*pl; // x,y,z,r,g,b,radius,shadow
  int transparent; float zmin,zmax; int spp; int ao; float aor; int vol; float volk; float sunsize; float time; int stars; float partamb;
} Scene;
static float LUT[256]; static int lutok=0;
static void initlut(void){ if(lutok)return; for(int i=0;i<256;i++)LUT[i]=powf(i/255.f,2.2f); lutok=1;}
static inline float hash(int x,int y,int z){uint32_t h=x*374761393u+y*668265263u+z*2147483647u*0+z*1274126177u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffffff)/16777216.f;}
enum{F_FRONT,F_BACK,F_RIGHT,F_LEFT,F_TOP,F_BOTTOM};
static inline void faceuv(int face,const float*f,const float*t,V p,float*u,float*v){
  float dx=t[0]-f[0],dy=t[1]-f[1],dz=t[2]-f[2];
  float a=0,b=0;
  switch(face){
    case F_FRONT:a=(p.x-f[0])/dx;b=(t[1]-p.y)/dy;break;
    case F_BACK:a=(t[0]-p.x)/dx;b=(t[1]-p.y)/dy;break;
    case F_RIGHT:a=(t[2]-p.z)/dz;b=(t[1]-p.y)/dy;break;
    case F_LEFT:a=(p.z-f[2])/dz;b=(t[1]-p.y)/dy;break;
    case F_TOP:a=(p.x-f[0])/dx;b=(p.z-f[2])/dz;break;
    default:a=(p.x-f[0])/dx;b=(t[2]-p.z)/dz;break;}
  *u=a;*v=b;}
typedef struct{float t;V n;V alb;float a;float emis;int id;int kind;int cx,cy,cz;int face;}Hit; // kind 1 world 2 part 3 translucent
static inline int samp(const Scene*s,const Part*p,int face,V lp,float*out){
  int o=p->tex[face]; if(o<0)return 0; float u,v; faceuv(face,p->f,p->t,lp,&u,&v);
  int w=p->tw[face],h=p->th[face]; int i=(int)(u*w),j=(int)(v*h); if(i<0)i=0;if(j<0)j=0;if(i>=w)i=w-1;if(j>=h)j=h-1;
  const float*q=s->atlas+4*(o+j*w+i); if(q[3]<0.5f)return 0; memcpy(out,q,16);return 1;}
static int parthit(const Scene*s,const Part*p,V o,V d,float tmax,float*tt,int*face,float*tx){
  const float*I=p->I;
  float ol[3]={I[0]*o.x+I[1]*o.y+I[2]*o.z+I[3],I[4]*o.x+I[5]*o.y+I[6]*o.z+I[7],I[8]*o.x+I[9]*o.y+I[10]*o.z+I[11]};
  float dl[3]={I[0]*d.x+I[1]*d.y+I[2]*d.z,I[4]*d.x+I[5]*d.y+I[6]*d.z,I[8]*d.x+I[9]*d.y+I[10]*d.z};
  float t0=-1e30f,t1=1e30f;int a0=0,a1=0;
  for(int k=0;k<3;k++){ float inv=1.f/(fabsf(dl[k])<1e-9f?(dl[k]<0?-1e-9f:1e-9f):dl[k]); float n=(p->f[k]-ol[k])*inv,x=(p->t[k]-ol[k])*inv; if(n>x){float q=n;n=x;x=q;}
    if(n>t0){t0=n;a0=k;} if(x<t1){t1=x;a1=k;} }
  if(t0>t1+1e-5f||t1<1e-3f)return 0;
  static const int neg[3]={F_LEFT,F_BOTTOM,F_BACK},pos[3]={F_RIGHT,F_TOP,F_FRONT};
  int fe=dl[a0]>0?neg[a0]:pos[a0];
  if(t0>1e-3f&&t0<tmax){ V lp=v3(ol[0]+dl[0]*t0,ol[1]+dl[1]*t0,ol[2]+dl[2]*t0);
    int fc=fe; if(p->tex[fc]<0&&p->dbl)fc=fe^1;
    if(samp(s,p,fc,lp,tx)){*tt=t0;*face=fe;return 1;} }
  if(p->dbl&&t1>1e-3f&&t1<tmax&&t1>t0+1e-4f){ int fx=dl[a1]>0?pos[a1]:neg[a1]; V lp=v3(ol[0]+dl[0]*t1,ol[1]+dl[1]*t1,ol[2]+dl[2]*t1);
    if(p->tex[fx^1]<0&&samp(s,p,fx,lp,tx)){*tt=t1;*face=fx^1;return 1;} }
  return 0;}
static inline int sph(const float*c,float r,V o,V d,float tmax){ V m=v3(c[0]-o.x,c[1]-o.y,c[2]-o.z); float b=dot(m,d),q=dot(m,m)-r*r; if(q>0&&b<0)return 0; float D=b*b-q; if(D<0)return 0; if(q>0&&b-sqrtf(D)>tmax)return 0; return 1;}
static int hitparts(const Scene*s,V o,V d,float tmax,int any,Hit*h){
  int got=0;float best=tmax;
  for(int g=0;g<s->ngrps;g++){ if(!sph(s->grps[g].c,s->grps[g].r,o,d,best))continue;
    for(int i=s->grps[g].a;i<s->grps[g].b;i++){ const Part*p=&s->parts[i]; if(!sph(p->c,p->r,o,d,best))continue;
      float t,tx[4];int fc; if(parthit(s,p,o,d,best+2e-3f,&t,&fc,tx)){ float te=t-(i-s->grps[g].a)*2e-5f; if(te<best){ got=1; if(any)return 1; best=te; h->t=t; h->alb=v3(tx[0],tx[1],tx[2]); h->a=tx[3]; h->id=i; h->face=fc; } } } }
  if(got){ const Part*p=&s->parts[h->id]; V n; static const float N[6][3]={{0,0,1},{0,0,-1},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0}}; const float*q=N[h->face]; const float*I=p->I;
    n=v3(I[0]*q[0]+I[4]*q[1]+I[8]*q[2],I[1]*q[0]+I[5]*q[1]+I[9]*q[2],I[2]*q[0]+I[6]*q[1]+I[10]*q[2]); n=norm(n); if(dot(n,d)>0)n=mul(n,-1); h->n=n; h->kind=2; h->emis=h->a>1.5f?1.f:0.f; }
  return got;}
static inline int cellid(const Scene*s,int x,int y,int z){ if(x<0||y<0||z<0||x>=s->nx||y>=s->ny||z>=s->nz)return 0; return s->grid[x+s->nx*(z+s->nz*y)];}
static inline int solid(const Scene*s,int x,int y,int z){int b=cellid(s,x,y,z);return b&&(s->flags[b]&1);}
static int hitworld(const Scene*s,V o,V d,float tmax,int primary,Hit*h){
  if(!s->grid)return 0;
  float t0=0,t1=tmax; float lo[3]={0,0,0},hi[3]={s->nx*S,s->ny*S,s->nz*S}; if(primary){lo[2]=s->zmin*S;hi[2]=s->zmax*S;}
  float O[3]={o.x,o.y,o.z},D[3]={d.x,d.y,d.z}; int ax=-1;
  for(int k=0;k<3;k++){ float inv=1.f/(fabsf(D[k])<1e-9f?1e-9f:D[k]); float a=(lo[k]-O[k])*inv,b=(hi[k]-O[k])*inv; if(a>b){float q=a;a=b;b=q;} if(a>t0){t0=a;ax=k;} if(b<t1)t1=b; }
  if(t0>=t1)return 0;
  float tt=t0; int c[3],st[3];float tm[3],td[3];
  for(int k=0;k<3;k++){ float p=O[k]+D[k]*(t0+1e-3f); int L=(int)(lo[k]/S),H=(int)(hi[k]/S)-1; c[k]=(int)floorf(p/S); if(c[k]<L)c[k]=L; if(c[k]>H)c[k]=H; st[k]=D[k]>0?1:-1;
    if(fabsf(D[k])<1e-9f){tm[k]=1e30f;td[k]=1e30f;} else {td[k]=S/fabsf(D[k]); tm[k]=((c[k]+(D[k]>0))*S-O[k])/D[k];} }
  int Lz=(int)(lo[2]/S),Hz=(int)(hi[2]/S);
  int prevtr=0;
  for(int it=0;it<900;it++){
    int b=s->grid[c[0]+s->nx*(c[2]+s->nz*c[1])];
    if(b){ int fl=s->flags[b];
      if(fl&8){ // cross plant
        float bx=c[0]*S,by=c[1]*S,bz=c[2]*S; float bt=1e30f;float tc[4];int got=0;V nn=v3(0,1,0);
        for(int q=0;q<2;q++){ V n=q?v3(.7071f,0,.7071f):v3(.7071f,0,-.7071f); V ce=v3(bx+8,by+8,bz+8); float dn=dot(d,n); if(fabsf(dn)<1e-6f)continue; float t=dot(sub(ce,o),n)/dn; if(t<tt-1e-3f||t<1e-2f||t>bt||t>tmax)continue; V p=add(o,mul(d,t)); float u=(p.x-bx)/S,v=1-(p.y-by)/S; if(u<0||u>=1||v<0||v>=1)continue;
          const uint8_t*tx=s->btex+4*(((b*6)*16+(int)(v*16))*16+(int)(u*16)); if(tx[3]<128)continue; bt=t;got=1;tc[0]=LUT[tx[0]];tc[1]=LUT[tx[1]];tc[2]=LUT[tx[2]];tc[3]=tx[3]; }
        if(got){ h->t=bt;h->n=nn;h->alb=v3(tc[0],tc[1],tc[2]);h->emis=s->emis[b]*(tc[3]>200?1:0);h->kind=1;h->id=-2-b;h->cx=c[0];h->cy=c[1];h->cz=c[2];h->face=6;return 1; }
      } else if(ax>=0||!(fl&1)||1){
        int face; if(ax<0){ face=-1; } else face= ax==0?(D[0]>0?F_LEFT:F_RIGHT):ax==1?(D[1]>0?F_BOTTOM:F_TOP):(D[2]>0?F_BACK:F_FRONT);
        if(face>=0&&!((fl&4)&&prevtr==b)){
          V p=add(o,mul(d,tt)); float f[3]={c[0]*S,c[1]*S,c[2]*S},t[3]={f[0]+S,f[1]+S,f[2]+S}; float u,v; faceuv(face,f,t,p,&u,&v); int i=(int)(u*16),j=(int)(v*16); i=i<0?0:i>15?15:i; j=j<0?0:j>15?15:j;
          const uint8_t*tx=s->btex+4*(((b*6+face)*16+j)*16+i);
          if(tx[3]>=(fl&2?128:1)&&!(!primary&&(fl&4))){ static const float N[6][3]={{0,0,1},{0,0,-1},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0}};
            h->t=tt;h->n=v3(N[face][0],N[face][1],N[face][2]);h->alb=v3(LUT[tx[0]],LUT[tx[1]],LUT[tx[2]]);h->a=tx[3]/255.f;h->emis=s->emis[b]*(tx[3]>200?1.f:0.f);h->kind=(fl&4)?3:1;h->id=-2-b;h->cx=c[0];h->cy=c[1];h->cz=c[2];h->face=face;return 1; }
        } }
      prevtr=(fl&4)?b:0;
    } else prevtr=0;
    int k=tm[0]<tm[1]?(tm[0]<tm[2]?0:2):(tm[1]<tm[2]?1:2);
    tt=tm[k]; if(tt>t1)return 0; tm[k]+=td[k]; c[k]+=st[k]; ax=k;
    if(c[0]<0||c[1]<0||c[0]>=s->nx||c[1]>=s->ny||c[2]<Lz||c[2]>=Hz)return 0;
  } return 0;}
static int occl(const Scene*s,V o,V d,float tmax){ Hit h; if(s->nparts&&hitparts(s,o,d,tmax,1,&h))return 1; return hitworld(s,o,d,tmax,0,&h);}
static V skycol(const Scene*s,V d){
  float k=d.y*0.5f+0.5f; k=k<0?0:k>1?1:k; float q=powf(k<0.5f?0:(k-0.5f)*2,0.55f); V c=mixv(v3(s->skyb[0],s->skyb[1],s->skyb[2]),v3(s->skyt[0],s->skyt[1],s->skyt[2]),q);
  if(s->stars){ // square stars
    float ax=fabsf(d.x),ay=fabsf(d.y),az=fabsf(d.z); float m=ax>ay?(ax>az?ax:az):(ay>az?ay:az); int f=m==ax?(d.x>0?0:1):m==ay?2:(d.z>0?3:4); float u=(m==ax?d.z:d.x)/m,v=(m==ay?d.z:d.y)/m; int R=s->stars; int iu=(int)floorf(u*R),iv=(int)floorf(v*R); float r=hash(iu,iv,f*7+1); if(r>0.9955f){ float b=0.25f+1.6f*hash(iu,iv,f+99)*hash(iu,iv,f+99); V tint=mixv(v3(.6f,.8f,1.2f),v3(1.3f,.7f,1.1f),hash(iu,iv,55)); c=add(c,mul(tint,b*(0.3f+0.7f*q))); } }
  if(s->sunsize>0){ V sd=norm(v3(s->sun[0],s->sun[1],s->sun[2])); V r=norm(cross(v3(0,1,0),sd)),u=cross(sd,r); float z=dot(d,sd); if(z>0){ float a=dot(d,r)/z,b=dot(d,u)/z; float e=fmaxf(fabsf(a),fabsf(b)); V sc=v3(s->sunc[0],s->sunc[1],s->sunc[2]); if(e<s->sunsize)c=add(c,mul(sc,e<s->sunsize*.72f?2.2f:1.2f)); c=add(c,mul(sc,0.16f*expf(-e*e*14)+0.10f*expf(-e*2.2f))); } }
  return c;}
static V wlight(const Scene*s,V p,V n){ // smoothed block light
  if(!s->light)return v3(0,0,0); V q=add(p,mul(n,7.9f)); float fx=q.x/S-.5f,fy=q.y/S-.5f,fz=q.z/S-.5f; int x=(int)floorf(fx),y=(int)floorf(fy),z=(int)floorf(fz); fx-=x;fy-=y;fz-=z; V a=v3(0,0,0);float w=0;
  for(int k=0;k<8;k++){int X=x+(k&1),Y=y+((k>>1)&1),Z=z+((k>>2)&1); if(X<0||Y<0||Z<0||X>=s->nx||Y>=s->ny||Z>=s->nz)continue; float ww=((k&1)?fx:1-fx)*(((k>>1)&1)?fy:1-fy)*(((k>>2)&1)?fz:1-fz); if(solid(s,X,Y,Z))continue; const float*l=s->light+3*(X+s->nx*(Z+s->nz*Y)); a=add(a,mul(v3(l[0],l[1],l[2]),ww));w+=ww;}
  return w>1e-4f?mul(a,1/w):a;}
static float wsky(const Scene*s,V p,V n){ if(!s->sky)return 1; V q=add(p,mul(n,7.9f)); float fx=q.x/S-.5f,fy=q.y/S-.5f,fz=q.z/S-.5f; int x=(int)floorf(fx),y=(int)floorf(fy),z=(int)floorf(fz); fx-=x;fy-=y;fz-=z; float a=0,w=0;
  for(int k=0;k<8;k++){int X=x+(k&1),Y=y+((k>>1)&1),Z=z+((k>>2)&1); float ww=((k&1)?fx:1-fx)*(((k>>1)&1)?fy:1-fy)*(((k>>2)&1)?fz:1-fz); if(X<0||Y<0||Z<0||X>=s->nx||Y>=s->ny||Z>=s->nz){a+=ww;w+=ww;continue;} if(solid(s,X,Y,Z))continue; a+=ww*s->sky[X+s->nx*(Z+s->nz*Y)];w+=ww;}
  return w>1e-4f?a/w:1;}
static float vao(const Scene*s,const Hit*h,V p){ // per-vertex occlusion
  if(h->face>5)return 0.92f; int n[3]={(int)h->n.x,(int)h->n.y,(int)h->n.z}; int c[3]={h->cx+n[0],h->cy+n[1],h->cz+n[2]}; int a=n[0]?1:0,b=n[2]?1:2; if(n[1]){a=0;b=2;} if(n[0]){a=1;b=2;} if(n[2]){a=0;b=1;}
  float P[3]={p.x/S,p.y/S,p.z/S}; float u=P[a]-floorf(P[a]),v=P[b]-floorf(P[b]); float r=0;
  for(int k=0;k<4;k++){ int su=(k&1)?1:-1,sv=(k&2)?1:-1; int q[3]={c[0],c[1],c[2]}; q[a]+=su; int s1=solid(s,q[0],q[1],q[2]); q[a]-=su;q[b]+=sv; int s2=solid(s,q[0],q[1],q[2]); q[a]+=su; int cc=solid(s,q[0],q[1],q[2]); float ao=(s1&&s2)?0.42f:1.f-0.2f*(s1+s2+cc); r+=ao*((k&1)?u:1-u)*((k&2)?v:1-v);} return r;}
static const float DIRS[12][3]={{0,0,1},{.8f,0,.6f},{-.8f,0,.6f},{0,.8f,.6f},{0,-.8f,.6f},{.57f,.57f,.59f},{-.57f,.57f,.59f},{.57f,-.57f,.59f},{-.57f,-.57f,.59f},{.35f,.1f,.93f},{-.1f,-.35f,.93f},{-.25f,.25f,.93f}};
static float partao(const Scene*s,V p,V n){ if(!s->ao||!s->nparts)return 1; V t=norm(fabsf(n.y)<.9f?cross(v3(0,1,0),n):cross(v3(1,0,0),n)),b=cross(n,t); float a=0,w=0; Hit h; V o=add(p,mul(n,.06f)); for(int i=0;i<12;i++){ V d=norm(add(add(mul(t,DIRS[i][0]),mul(b,DIRS[i][1])),mul(n,DIRS[i][2]))); float k=DIRS[i][2]; w+=k; h.t=0; if(hitparts(s,o,d,s->aor,0,&h)) a+=k*(1-0.75f*h.t/s->aor); } return 1-0.8f*a/w;}
static int nearparts(const Scene*s,V p,float pad){ for(int g=0;g<s->ngrps;g++){ V q=sub(p,v3(s->grps[g].c[0],s->grps[g].c[1],s->grps[g].c[2])); float r=s->grps[g].r+pad; if(dot(q,q)<r*r)return 1;} return 0;}
static V shade(const Scene*s,V o,V d,const Hit*h,V sunj){
  V p=add(o,mul(d,h->t)); V n=h->n; 
  float ao=h->kind==2?partao(s,p,n):vao(s,h,p)*(nearparts(s,p,s->aor*.5f)?partao(s,p,n):1);
  V sd=norm(add(v3(s->sun[0],s->sun[1],s->sun[2]),sunj)); float nl=dot(n,sd); if(h->face>5&&h->kind!=2)nl=fmaxf(nl,.6f); float sh=0; V po=add(p,mul(n,.08f)); float sk=s->grid?wsky(s,p,n):1;
  if(nl>0&&(s->sunc[0]+s->sunc[1]+s->sunc[2])>0) sh=occl(s,po,sd,4000)?0:nl;
  V L=mul(v3(s->sunc[0],s->sunc[1],s->sunc[2]),sh);
  float up=n.y*.5f+.5f; V A=mixv(v3(s->ambg[0],s->ambg[1],s->ambg[2]),v3(s->amb[0],s->amb[1],s->amb[2]),up); float side=1-0.12f*fabsf(n.x); A=mul(A,ao*(0.25f+0.75f*sk)*side*(h->kind==2?s->partamb:1)); L=add(L,A);
  if(s->light)L=add(L,mul(wlight(s,p,n),ao));
  for(int i=0;i<s->npl;i++){ const float*q=s->pl+8*i; V l=v3(q[0]-p.x,q[1]-p.y,q[2]-p.z); float dd=sqrtf(dot(l,l)); if(dd>q[6])continue; l=mul(l,1/dd); float k=dot(n,l)*.8f+.2f; if(k<=0)continue; float f=1-dd/q[6]; f*=f; if(q[7]>0&&occl(s,po,l,dd-1))continue; L=add(L,mul(v3(q[3],q[4],q[5]),k*f*ao)); }
  if(h->kind==2){ V r=norm(v3(s->rim[0],s->rim[1],s->rim[2])); float k=dot(n,r); float fr=1-fabsf(dot(n,d)); if(k>0)L=add(L,mul(v3(s->rimc[0],s->rimc[1],s->rimc[2]),k*(.35f+.65f*fr))); }
  V c=mulv(h->alb,L); if(h->emis>0){ float e=h->kind==2?1.25f:h->emis; c=add(mul(c,.3f),mul(h->alb,e)); }
  return c;}
static V fogit(const Scene*s,V o,V d,float t,V c){ if(s->fogd<=0)return c; float dy=d.y; float od; if(s->fogh>0){ float y0=(o.y-s->fogy)*s->fogh; float k=dy*s->fogh; float e0=expf(-fmaxf(y0,-4)); od=fabsf(k*t)<1e-3f?e0*t:e0*(1-expf(-k*t))/k; if(od<0)od=0; } else od=t; float f=1-expf(-od*s->fogd); if(f>1)f=1; return mixv(c,v3(s->fog[0],s->fog[1],s->fog[2]),f);}
static V trace(const Scene*s,V o,V d,V sj,int depth,int primary,float*al,float*dep,int*id){
  Hit h,w; float tm=1e6f; int a=s->nparts?hitparts(s,o,d,tm,0,&h):0; int b=hitworld(s,o,d,a?h.t:tm,primary?1:2,&w); if(b)h=w; 
  if(!a&&!b){ if(primary){*al=s->transparent?0:1;*dep=1e6f;*id=-1;} V c=skycol(s,d); return c; }
  if(primary){*al=1;*dep=h.t;*id=h.id;}
  V c;
  if(h.kind==3){ V p=add(o,mul(d,h.t)); float ph=s->time; V n=h.n; if(h.face==F_TOP){ int ix=(int)floorf(p.x),iz=(int)floorf(p.z); n=norm(v3(.035f*sinf(ix*.55f+iz*.21f+ph)+.02f*(hash(ix/2,iz/2,(int)(ph*3))-.5f),1,.05f*sinf(iz*.7f-ix*.17f+ph*1.3f))); }
    float cs=fabsf(dot(n,d)); float fr=.08f+.92f*powf(1-cs,4); V rd=norm(sub(d,mul(n,2*dot(n,d)))); V po=add(p,mul(h.n,.05f)); V refl=v3(0,0,0),refr; float _a,_d;int _i;
    if(depth>0){ refl=trace(s,po,rd,sj,depth-1,0,&_a,&_d,&_i); Hit q; V pi=add(p,mul(d,.05f)); 
      refr=trace(s,pi,d,sj,depth-1,0,&_a,&_d,&_i);} else {refl=skycol(s,rd);refr=h.alb;}
    V body=shade(s,o,d,&h,sj); c=mixv(mixv(mulv(refr,add(mul(h.alb,.8f),v3(.2f,.2f,.2f))),body,h.a),refl,fr); }
  else c=shade(s,o,d,&h,sj);
  c=fogit(s,o,d,h.t,c);
  if(primary&&s->vol>0){ float T=h.t<1400?h.t:1400; float acc=0; V sd=norm(v3(s->sun[0],s->sun[1],s->sun[2])); float jj=hash((int)(d.x*9e4f),(int)(d.y*9e4f),3); for(int i=0;i<s->vol;i++){ V p=add(o,mul(d,T*(i+jj)/s->vol)); if(!occl(s,p,sd,3000))acc+=1; } acc*=T/s->vol; float ph=powf(fmaxf(dot(d,sd),0),4)*.8f+.35f; c=add(c,mul(v3(s->sunc[0],s->sunc[1],s->sunc[2]),acc*s->volk*ph)); }
  return c;}
int vox_sizes(int*a){a[0]=sizeof(Part);a[1]=sizeof(Grp);a[2]=sizeof(Scene);return 0;}
void vox_render(const Scene*s,int W,int H,float*rgba,float*depth,int*ids){
  initlut(); int k=s->spp; V R=v3(s->right[0],s->right[1],s->right[2]),U=v3(s->up[0],s->up[1],s->up[2]),F=v3(s->fwd[0],s->fwd[1],s->fwd[2]),C=v3(s->cam[0],s->cam[1],s->cam[2]); float sc=tanf(s->fov*.5f*3.14159265f/180)*2/H;
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ V acc=v3(0,0,0);float A=0; 
    for(int j=0;j<k;j++)for(int i=0;i<k;i++){ float px=(x+(i+.5f)/k-W*.5f+s->cx)*sc,py=-(y+(j+.5f)/k-H*.5f+s->cy)*sc; V d=norm(add(add(F,mul(R,px)),mul(U,py))); int q=j*k+i; float a1=q*2.399963f,rr=.022f*sqrtf((q+.5f)/(k*k)); V sj=v3(cosf(a1)*rr,0,sinf(a1)*rr); float al,dp;int id; V c=trace(s,C,d,sj,1,1,&al,&dp,&id); acc=add(acc,mul(c,al));A+=al; if(i==k/2&&j==k/2){depth[y*W+x]=dp*dot(d,F);ids[y*W+x]=id;} }
    float n=1.f/(k*k); float*o=rgba+4*(y*W+x); o[0]=acc.x*n;o[1]=acc.y*n;o[2]=acc.z*n;o[3]=A*n; } }
// light flood fill
void vox_flood(int nx,int ny,int nz,const uint8_t*grid,const uint8_t*flags,const float*src,float*out,float fall,int iters){
  memcpy(out,src,sizeof(float)*3*nx*ny*nz); size_t N=(size_t)nx*ny*nz; float*tmp=malloc(N*12);
  for(int it=0;it<iters;it++){ memcpy(tmp,out,N*12);
    #pragma omp parallel for
    for(int y=0;y<ny;y++)for(int z=0;z<nz;z++)for(int x=0;x<nx;x++){ size_t i=x+(size_t)nx*(z+nz*y); int b=grid[i]; if(b&&(flags[b]&1))continue; for(int c=0;c<3;c++){ float m=tmp[3*i+c]; 
      #define T(q) {float v=tmp[3*(q)+c]*fall; if(v>m)m=v;}
      if(x)T(i-1) if(x<nx-1)T(i+1) if(z)T(i-nx) if(z<nz-1)T(i+nx) if(y)T(i-(size_t)nx*nz) if(y<ny-1)T(i+(size_t)nx*nz)
      out[3*i+c]=m; } } } free(tmp);}
