#!/usr/bin/env python3
"""Records a song as a gameplay video: the intro cutscene (if any), the whole song played by a simulated player, and the mixed audio.
Usage: python3 record.py <mod> <out.mp4> --song <id> [--difficulty hard] [--base DIR] [--fps 60] [--intro video.mp4] [--intro-cut seconds] [--seconds N]
--base (see fetch_base.py) draws the official arrows and interface. --intro-cut is where the song script cuts the video."""
import argparse,base64,functools,http.server,json,os,shutil,subprocess,sys,tempfile,threading
ap=argparse.ArgumentParser()
for a,k in (('mod',{}),('out',{}),('--song',dict(required=True)),('--difficulty',dict(default='hard')),('--base',{}),('--fps',dict(type=int,default=60)),('--intro',{}),('--intro-cut',dict(type=float)),('--seconds',dict(type=float))): ap.add_argument(a,**k)
A=ap.parse_args();H=os.path.dirname(os.path.abspath(__file__));W=tempfile.mkdtemp(prefix='bench-');dur=lambda f:float(subprocess.check_output(['ffprobe','-v','0','-show_entries','format=duration','-of','csv=p=0',f]))
subprocess.run([sys.executable,H+'/build.py',A.mod,W,'--scale','1']+(['--base',A.base] if A.base else []),check=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=W));threading.Thread(target=sv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
ex=next((x for x in map(shutil.which,('google-chrome','chromium','chromium-browser','chrome')) if x),None);G=W+'/game.mp4';n=60//A.fps
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=ex,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']);p=b.new_page(viewport={'width':1280,'height':800});p.on('console',lambda m:print('  ',m.text[:300]) if m.text.startswith('WARNING') else None)
    p.goto(f'http://127.0.0.1:{sv.server_port}/index.html?test');p.wait_for_function('()=>window.READY')
    p.evaluate("()=>{let k=0;AUTO=n=>n.off??(n.off=((++k*7919)%100-50)*(k%9?.7:1.5));}")           # mostly sick, a few good
    p.evaluate(f"()=>playSong({json.dumps(A.song)},{json.dumps(A.difficulty)},true)")
    for i in range(4000):
        p.wait_for_timeout(5 if i>300 else 40);p.evaluate("()=>{if(!(PS()&&PS().started))tick(1/60,false)}")
        if p.evaluate("()=>!!(PS()&&PS().started)"): break
    else: sys.exit('the song did not start')
    lead=p.evaluate("()=>PS().inst.time/1000");total=min(A.seconds or 9e9,dur(f'{A.mod}/songs/{A.song}/Inst.ogg')-lead-.05)
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(A.fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','18',G],stdin=subprocess.PIPE)
    for f in range(int(total*A.fps)):
        ff.stdin.write(base64.b64decode(p.evaluate(f"()=>{{for(let i=1;i<{n};i++)tick(1/60,false);tick(1/60,true);return cv.toDataURL('image/jpeg',.93)}}").split(',')[1]))
        if f%(A.fps*10)==0: print(f'{f/A.fps:.0f}/{total:.0f} s',flush=True)
    ff.stdin.close();ff.wait();print(json.dumps(p.evaluate("()=>PS().tally")));b.close()
S=[f'{A.mod}/songs/{A.song}/{f}' for f in sorted(os.listdir(f'{A.mod}/songs/{A.song}')) if f.endswith('.ogg')];C=['ffmpeg','-v','error','-y','-i',G]+sum([['-ss',str(lead),'-i',s] for s in S],[])
F=''.join(f'[{i+1}:a]' for i in range(len(S)))+f'amix=inputs={len(S)}:normalize=0:duration=longest,volume=-2dB,alimiter=limit=.93:level=0,aresample=44100,aformat=channel_layouts=stereo[ga];[0:v]setsar=1[gv]'
if A.intro:
    c=A.intro_cut or dur(A.intro);C+=['-i',A.intro];k=len(S)+1
    F+=f';[{k}:v]trim=0:{c},setpts=PTS-STARTPTS,scale=1280:720,fps={A.fps},setsar=1[iv];[{k}:a]atrim=0:{c},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo[ia];[iv][ia][gv][ga]concat=n=2:v=1:a=1[v][a]'
else: F+=';[gv]null[v];[ga]anull[a]'
subprocess.run(C+['-filter_complex',F,'-map','[v]','-map','[a]','-shortest','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',A.out],check=True);shutil.rmtree(W);print('Ready:',A.out,round(dur(A.out),1),'s')
