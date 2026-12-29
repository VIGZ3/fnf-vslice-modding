#!/usr/bin/env python3
"""Downloads the few official files the bench needs to look like the real game (arrows, splashes, ratings, countdown, health bar, font).
Usage: python3 fetch_base.py <folder>      then: run.py / record.py ... --base <folder>
These files belong to The Funkin' Crew and are NOT free to redistribute (funkin.assets/LICENSE.md). Use them to preview and record
gameplay; never copy them into a mod, a repository or anything you deliver. The mod doesn't need them: the player's game has them."""
import os,shutil,subprocess,sys
O=os.path.abspath(sys.argv[1]);R=O+'/.funkin.assets';G=lambda *a:subprocess.run(['git','-C',R,*a],check=True)
if not os.path.isdir(R): subprocess.run(['git','clone','-q','--depth','1','--filter=blob:none','--no-checkout','https://github.com/FunkinCrew/funkin.assets',R],check=True)
W=['preload/data/notestyles/funkin.json','preload/images/ui/popup/funkin/','shared/images/ui/countdown/funkin/','shared/sounds/gameplay/countdown/funkin/','fonts/vcr.ttf']+[f'shared/images/{n}.' for n in('notes','noteStrumline','noteSplashes','holdCoverPurple','holdCoverBlue','holdCoverGreen','holdCoverRed','NOTE_hold_assets','healthBar')]
L=[f for f in subprocess.check_output(['git','-C',R,'ls-tree','-r','HEAD','--name-only'],text=True).split('\n') if any(f.startswith(w) for w in W) and not f.endswith('.mp3')]
if not L: sys.exit('The official repository changed its layout: update W')
G('checkout','-q','HEAD','--',*L)
for f in L:
    d=os.path.join(O,os.path.basename(f) if f.startswith('fonts/') else f[8:] if f.startswith('preload/') else f);os.makedirs(os.path.dirname(d),exist_ok=True);shutil.copy(f'{R}/{f}',d)
open(O+'/.gitignore','w').write('*\n');print(len(L),'official files in',O)
