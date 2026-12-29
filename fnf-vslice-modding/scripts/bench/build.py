#!/usr/bin/env python3
"""Prepares a mod for the web test bench.  Usage: python3 build.py <mod> <out> [--scale .5] [--base <folder made by fetch_base.py>]
Converts PNG to WebP (characters are shrunk by --scale) and OGG to MP3, and translates the .hxc files to JS. Requires Pillow, ffmpeg and node."""
import argparse,json,os,re,shutil,subprocess,xml.etree.ElementTree as ET
from PIL import Image
ap=argparse.ArgumentParser();ap.add_argument('mod');ap.add_argument('out');ap.add_argument('--scale',type=float,default=.5);ap.add_argument('--base');A=ap.parse_args();M,O=A.mod,A.out;H=os.path.dirname(os.path.abspath(__file__));os.makedirs(O+'/a',exist_ok=True);m={'img':{},'snd':{},'json':{},'frag':{}}
stale=lambda o,p:not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(p)
for root,r,fs in [(q,r,fs) for q in(A.base,M) if q for r,_,fs in os.walk(q)]:            # base game first, the mod overrides it
    for f in fs:
        p=os.path.join(r,f);b,e=os.path.splitext(os.path.relpath(p,root).replace(os.sep,'/'));u='a/'+re.sub(r'[^\w-]','_',b)
        if e=='.png':
            im=Image.open(p);w,h=im.size;d=m['img'][b]={'u':u+'.webp','w':w,'h':h};x=p[:-3]+'xml'
            if os.path.exists(x): d['fr']=[[t.get('name')]+[int(float(t.get(a,q))) for a,q in(('x',0),('y',0),('width',0),('height',0),('frameX',0),('frameY',0),('frameWidth',t.get('width')),('frameHeight',t.get('height')))] for t in ET.parse(x).getroot().iter('SubTexture')]
            if stale(f'{O}/{u}.webp',p):
                im=im.convert('RGBA')
                if '/characters/' in b and max(w,h)>1024: im=im.convert('RGBa').resize((round(w*A.scale),round(h*A.scale)),Image.LANCZOS).convert('RGBA')
                im.save(f'{O}/{u}.webp',quality=84)
        elif e=='.ogg':
            m['snd'][b]={'u':u+'.mp3','d':float(subprocess.check_output(['ffprobe','-v','0','-show_entries','format=duration','-of','csv=p=0',p]))}
            if stale(f'{O}/{u}.mp3',p): subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',p,'-b:a','128k',f'{O}/{u}.mp3'],check=True)
        elif e=='.json' and not f.startswith('_'): m['json'][b]=json.load(open(p,encoding='utf-8'))
        elif e=='.frag': m['frag'][os.path.splitext(f)[0]]=open(p,encoding='utf-8').read()
if A.base and os.path.exists(A.base+'/vcr.ttf'): shutil.copy(A.base+'/vcr.ttf',O+'/a/vcr.ttf');m['font']='a/vcr.ttf'
open(O+'/data.js','w',encoding='utf-8').write('window.MAN='+json.dumps(m,ensure_ascii=False)+';\n')
s=M+'/scripts';open(O+'/scripts.js','w',encoding='utf-8').write(subprocess.check_output(['node',H+'/hx2js.js',s]).decode() if os.path.isdir(s) else '')
for f in('engine.js','game.js','ui.js','index.html'): shutil.copy(f'{H}/{f}',O)
print('Ready:',O)
