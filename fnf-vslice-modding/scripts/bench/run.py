#!/usr/bin/env python3
"""Runs a whole mod in the bench: every song, with a simulated player, saving screenshots and errors.
Usage: python3 run.py <mod> <out> [--difficulty hard] [--story] [--fail] [--base DIR]
--story turns on cutscenes and dialogue; --fail hits no notes, to test death and retry.
--base uses the official arrows and interface downloaded with fetch_base.py.
Requires playwright (Python) and Chrome or Chromium."""
import argparse,base64,functools,http.server,json,os,shutil,subprocess,sys,threading
ap=argparse.ArgumentParser();ap.add_argument('mod');ap.add_argument('out');ap.add_argument('--difficulty',default='hard');ap.add_argument('--story',action='store_true');ap.add_argument('--fail',action='store_true');ap.add_argument('--base');A=ap.parse_args()
H=os.path.dirname(os.path.abspath(__file__));W=os.path.abspath(A.out);subprocess.run([sys.executable,H+'/build.py',A.mod,W]+(['--base',A.base] if A.base else []),check=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=W));threading.Thread(target=sv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
ex=next((x for x in map(shutil.which,('google-chrome','chromium','chromium-browser','chrome')) if x),None);problems=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=ex,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']);p=b.new_page(viewport={'width':1280,'height':800})
    p.on('console',lambda m:(problems.append(m.text),print('  ',m.text[:500])) if m.text.startswith('WARNING') and m.text not in problems else None);p.on('pageerror',lambda e:(problems.append(str(e)),print('   ERROR',e)))
    p.goto(f'http://127.0.0.1:{sv.server_port}/index.html?test');p.wait_for_function('()=>window.READY')
    V={os.path.splitext(f)[0]:float(subprocess.check_output(['ffprobe','-v','0','-show_entries','format=duration','-of','csv=p=0',os.path.join(r,f)])) for r,_,fs in os.walk(A.mod+'/videos') for f in fs if f.endswith('.mp4')};p.evaluate(f'()=>{{window.SIMV={json.dumps(V)}}}')
    run=lambda s:p.evaluate(f'()=>{{for(let i=0;i<{int(s*60)};i++)tick(1/60,false);tick(.0001,true);}}')
    def shot(n): open(f'{W}/{n}.jpg','wb').write(base64.b64decode(p.evaluate("()=>{tick(.0001,true);return cv.toDataURL('image/jpeg',.88)}").split(',')[1]))
    # simulated player: hits with up to ±70 ms of error, and SPACE every 5 seconds
    if not A.fail: p.evaluate("()=>{let k=0;AUTO=n=>n.off??(n.off=((++k*7919)%100-50)*1.4);}")
    for s in p.evaluate('()=>L'):
        print('==',s,A.difficulty);p.evaluate(f"()=>playSong({json.dumps(s)},{json.dumps(A.difficulty)},{str(A.story).lower()})")
        for _ in range(200):
            p.wait_for_timeout(100);run(.02)
            if p.evaluate("()=>!!(PS()&&PS().ready)"): break
        else: print('   did not load');problems.append(s);continue
        for i in range(120):
            run(.5)
            if p.evaluate("()=>!!PS().currentConversation"): run(1);shot(f'{s}-dialogue{i:03d}');p.evaluate("()=>{const c=PS().currentConversation;if(c){c.n=c.full.length;press('Enter')}}")
            elif p.evaluate("()=>PS().isInCutscene") and i%3==2: shot(f'{s}-cutscene{i:03d}')
            if p.evaluate("()=>PS().started"): break
        t=0
        while t<900:
            run(5);t+=5;e=p.evaluate("()=>({pos:PS().inst.time/1000,ended:!!PS().ending,dead:PS().isGameOverState,health:PS().health,score:PS().songScore|0,tally:PS().tally})")
            if t%15==0 or e['ended']: shot(f'{s}-{t:03d}')
            p.evaluate("()=>{press('Space')}")
            if e['dead']:
                run(3);shot(f'{s}-death');p.evaluate("()=>press('Enter')");run(4);print('   died at',round(t),'s; retry:',p.evaluate("()=>!PS().isGameOverState&&PS().health===1"));break
            if e['ended']: break
        print('  ',json.dumps(e))
    b.close()
print(f'{len(set(problems))} distinct problems. Screenshots in {W}');sys.exit(1 if problems else 0)
