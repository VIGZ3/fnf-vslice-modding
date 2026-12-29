from human import *
SK=pal('#8a4a78','#b8648c','#dd8aa6','#f4aebd','#ffc8d0','#ffdcdc','#fff0ea')
HO=pal('#0c2a4a','#0f4263','#11607c','#148694','#1fb0a8','#4fd3bc','#98efd2')
SH=pal('#14122c','#1e1c42','#2b2a5c','#3b3d78','#545a9a')
WH=pal('#6b6f9c','#a3a8cc','#d3d8ee','#f1f4ff','#ffffff')
OR=pal('#8c2f1c','#c9481f','#f2742a','#ffa64a','#ffd68a')
BK=pal('#0d0b1a','#191628','#28243c','#3d3857','#5b5578')
CY=pal('#0a4a78','#0f7fb0','#19b8dc','#59e4f4','#b6fbff')
AM=pal('#2a0f5c','#4a1c98','#7434cc','#a25cf0','#cf94ff','#f0d0ff','#ffffff')
FC={'k':'#1c1030','K':'#38204c','w':'#ffffff','c':('#4fe6ff','g'),'m':'#6a1c3c','t':'#ff7c90','r':'#ff8ea6','T':'#ffffff','b':'#a24e78','d':'#5b2048','x':'#ffffff'}
F={ # 16x11 face
'idle':['................','................','..kkk......kkk..','.kkwkk....kkwkk.','.kwwkk....kwwkk.','.kkkkk....kkkkk.','.kKcKk....kKcKk.','..kkk......kkk..','.rr..b....b..rr.','......bbbb......','................'],
'blink':['................','................','................','................','................','.kkkkk....kkkkk.','................','................','.rr..b....b..rr.','......bbbb......','................'],
'A':['................','..kkk......kkk..','.kkwkk....kkwkk.','.kwwkk....kwwkk.','.kKcKk....kKcKk.','..kkk......kkk..','.rr.mmmmmmmm.rr.','....mTTTTTTm....','....mmddddmm....','....mmttttmm....','.....mmmmmm.....'],
'O':['................','..kkk......kkk..','.kkwkk....kkwkk.','.kwwkk....kwwkk.','.kKcKk....kKcKk.','..kkk......kkk..','.rr..mmmmmm..rr.','....mmddddmm....','....mddddddm....','....mmttttmm....','.....mmmmmm.....'],
'E':['................','................','..kk........kk..','.kk.kk....kk.kk.','kk...kk..kk...kk','................','.rrmmmmmmmmmmrr.','...mTTTTTTTTm...','...mmttttttmm...','....mmmmmmmm....','................'],
'I':['................','..kkk......kkk..','.kkwkk....kkwkk.','.kwwkk....kwwkk.','.kKcKk....kKcKk.','..kkk......kkk..','.rrmmmmmmmmmmrr.','...mTTTTTTTTm...','...mTTTTTTTTm...','....mmmmmmmm....','................'],
'miss':['................','.k............k.','..kk........kk..','...kkk....kkk...','.kkkkk....kkkkk.','.kwKKk....kKKwk.','..kkk......kkk..','.c....mmmm....c.','.c..mmddddmm..c.','....mdddtddm....','.....mmmmmm.....'],
'dead':['................','.k...k....k...k.','..k.k......k.k..','...k........k...','..k.k......k.k..','.k...k....k...k.','................','......mmmm......','.....mddddm.....','.....m.tt.m.....','.......tt.......'],
'fury':['................','.kk..........kk.','..kkk......kkk..','.ckkkk....kkkkc.','.ccwkk....kkwcc.','.cccck....kcccc.','..ccc......ccc..','.rr.mmmmmmmm.rr.','....mTTTTTTm....','....mmttttmm....','.....mmmmmm.....'],
}
GILL=['...a..b..c.d','.a.a.bb.cc.d','aabbbbbbcccd','aabbbbbbcccd','.a.a.bb.cc.d','...a..b..c.d']
GC={'a':'#c8487c','b':'#f0608c','c':'#ff9a6e',"d":('#ffe08a','g')}
def hoodie(fc,h,w,s=0): return solid(HO,cloth(h,w,4+(fc=='top')-(fc in('back','bottom')),11+s,.9))
def make():
    H=Human(hipY=10,legX=2.75,ankleY=2.5,shoulder=(7,19),elbowY=14.5,handY=10,neckY=20.5);r=H.r
    # torso
    def tor(fc,h,w):
        i=cloth(h,w,4-(fc=='back'),3 if fc=='front' else 5,.9);im=rgba(solid(HO,i))
        if fc=='front':
            im[:,w//2-1:w//2+1,:3]=HO[2];im[0:4,3,:3]=hexc('#ffffff');im[0:4,6,:3]=hexc('#ffffff')
            im[7:,1:4,:3]=HO[3];im[7,1:4,:3]=HO[1];im[7:,6:9,:3]=HO[3];im[7,6:9,:3]=HO[1]
            im=art(['']*4+['..v','.vVv','..v'],{'v':('#a25cf0','g'),'V':('#ffffff','g')},im)
        if fc in('front','back','left','right'): im[-1,:,:3]=OR[2];im[-2,:,:3]=HO[1]
        return im
    r.add(box((-5,10,-3),(5,20,3),tor),'torso')
    r.add(box((-5,18,-6),(5,22,-2),lambda fc,h,w:hoodie(fc,h,w,9),[((0,19,-3),(-14,0,0))]),'torso')
    # hood collar
    r.add(box((-4,19,-2),(4,21,3),lambda fc,h,w:solid(HO,cloth(h,w,2,21,.4))),'torso')
    # arms
    for sd,x in (('L',-1),('R',1)):
        a=box((5,14,-2),(9,20,2),lambda fc,h,w:hoodie(fc,h,w,30));b=box((5,10,-2),(9,15,2),lambda fc,h,w:solid(HO,np.where(np.mgrid[0:h,0:w][0]>=h-1,1,cloth(h,w,4,37,.7))),[((7,14.5,0),(0,0,0),(0,0,0),.96)])
        ha=box((5,7,-2),(9,11,2),lambda fc,h,w:solid(SK,skin(h,w,4-(fc=='bottom'),44)),[((7,9,0),(0,0,0),(0,0,0),.92)]);th=box((4,8,0),(5,10,2),lambda fc,h,w:solid(SK,skin(h,w,3,45)))
        for q,bn in ((a,'arm'),(b,'fore'),(ha,'hand'),(th,'hand')): r.add(q if x>0 else mirror2(q),bn+sd)
        lg=box((.75,2,-2),(4.75,11,2),lambda fc,h,w:solid(SH,np.where(np.mgrid[0:h,0:w][0]>=h-3,-9,cloth(h,w,2,50,.8))) if fc!='x' else None)
        def leg(fc,h,w):
            i=cloth(h,w,2,50,.8);im=solid(SH,i)
            if fc not in('top','bottom'): im[-3:]=solid(SK,skin(3,w,3,52));im[-4]=SH[4]
            return im
        lg=box((.75,2,-2),(4.75,11,2),leg)
        def shoe(fc,h,w):
            if fc=='top': im=solid(OR,skin(h,w,3,60));im[2:5:2]=WH[4];im[:2]=OR[1];return im
            im=solid(OR,skin(h,w,2,61))
            if fc!='bottom': im[-1]=WH[3];im[0]=OR[3]
            return im
        sh=box((.25,0,-2.5),(5.25,3,5.5),shoe)
        r.add(lg if x>0 else mirror2(lg),'leg'+sd);r.add(sh if x>0 else mirror2(sh),'foot'+sd)
    # head
    def hd(fc,h,w):
        im=solid(SK,skin(h,w,4+(fc=='top')-(fc=='back'),70+len(fc)))
        if fc in('right','left'):
            for (y,q) in ((2,2),(4,9),(8,7)): im[y,q:q+2]=SK[2]
        if fc=='top':
            for (y,q) in ((3,3),(7,11),(9,6),(2,12)): im[y,q:q+2]=SK[3]
        return rgba(im)
    hb=box((-8,20,-6),(8,31,6),hd);base=hb['tex']['front'];hb['tex']['front']=art(F['idle'],FC,base);r.add(hb,'head','head')
    for k,v in F.items(): r.variant('head','front',k,art(v,FC,base))
    # head fin
    # headphones
    r.add(box((-9,30.5,-1.5),(9,32.5,1.5),lambda fc,h,w:solid(BK,cloth(h,w,3 if fc=='top' else 2,80,.5))),'head')
    def cup(fc,h,w):
        im=rgba(solid(BK,skin(h,w,2,81)))
        if fc in('right',) and h==8:
            im=art(['........','..cccc..','.cc..cc.','.c.CC.c.','.c.CC.c.','.cc..cc.','..cccc..','........'],{'c':('#19b8dc','g'),'C':('#b6fbff','g')},im)
        return im
    for x in (1,-1):
        c=box((8,22,-4),(11,30,4),cup);r.add(c if x>0 else mirror2(c),'head')
    # gills
    g=art(GILL,GC)
    for i,(y,z,rz,ry) in enumerate(((29,-3,38,20),(25.5,-4,6,26),(22,-3.5,-22,22))):
        for x in (1,-1):
            bn=f"gill{'R' if x>0 else 'L'}{i}";r.bone(bn,'head',(x*8,y,z));c=card((14,y,z),g,[((8,y,z),(0,ry,rz))]);r.add(c if x>0 else mirror2(c),bn)
    # tail
    prev='hip'
    for i,(a,b,hh,wd) in enumerate(((-3,-9,5,4),(-8.5,-14,4,3),(-13.5,-20,3,2))):
        bn=f'tail{i}';r.bone(bn,prev,(0,10.5-i*1.0,a));prev=bn;yy=10.5-i*1.0
        r.add(box((-wd/2,yy-hh/2,b),(wd/2,yy+hh/2,a if (a-b)%1==0 else b+math.ceil(a-b)),lambda fc,h,w:solid(SK,skin(h,w,4-(fc=='bottom')*2,90+i))),bn)
        n=6;fin=art(['.a.a.a','aabaab','bbbbbb'] if i<2 else ['a.a...','aaba..','bbbbb.'],{'a':'#ff9a6e','b':'#f0608c'});r.add(card((0,yy+hh/2+1.5,(a+b)/2),fin[:, ::-1],axis='x'),bn)
    # crystal microphone in L hand
    r.bone('mic','handL',(-7,9,1));r.bone('micR','handR',(7,9,1))
    r.add(box((-8,7,3),(-6,9,9),lambda fc,h,w:solid(BK,skin(h,w,3,95)),[((-7,8,3),(-18,0,0))]),'mic')
    def cr(fc,h,w): return glow(solid(AM,crystal(h,w,97,7)),crystal(h,w,97,7)>=4)
    r.add(box((-9,6,9),(-5,10,14),cr,[((-7,8,3),(-18,0,0))]),'mic');r.add(box((-8,7,14),(-6,9,16),cr,[((-7,8,3),(-18,0,0))]),'mic')
    r.build();return H
def mirror2(p):
    q=mirror({**p,'tr':[(a[0],a[1]) for a in p['tr']]});tr=[]
    for a,b in zip(p['tr'],q['tr']): tr.append(b+tuple(a[2:]) if len(a)>2 else b)
    q['tr']=tr
    if p.get('double'):
        t=q['tex']
        if t.get('right') is None and t.get('left') is not None: t['right']=t['left'][:,::-1];t['left']=None
    return q
if __name__=='__main__':
    import time;H=make();t=time.time();P=H.pose(armL=(-70,0,10),foreL=(-60,0,-30),armR=(10,0,12),foreR=(-30,0,0),tex={'head':'A'},head=(-6,8,4))
    a=sprite(H.r,H.pose(armL=(-20,0,-10),foreL=(-70,0,20),armR=(12,0,14),foreR=(-25,0,0)),-40);b=sprite(H.r,P,-40);c=sprite(H.r,P,150);d=sprite(H.r,H.pose(tex={'head':'I'}),0);print(time.time()-t)
    im=np.concatenate([a,b,c,d],1);bg=np.full(im.shape[:2]+(3,),(120,150,170),float);A=im[...,3:]/255.;save('axolotl-preview.png',(im[...,:3]*A+bg*(1-A)).astype('u1'))
