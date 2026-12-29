// Minimal bench interface: pick song and difficulty. Arrows or ASWD to play, Enter pauses, Space is the action key.
const OPT={bot:/bot/.test(location.search)};const $=i=>document.getElementById(i);
const UI={hide(){},title(){},loading(){},options(){},credits(){},pause(){const p=PS();p.paused=!p.paused;if(ac)p.paused?ac.suspend():ac.resume();},results(p){p.paused=true;console.log('RESULT '+JSON.stringify(p.tally)+' '+Math.floor(p.songScore));},video(k,f){console.log('VIDEO '+k);setTimeout(f,0);}};
addEventListener('keydown',e=>{if(e.code==='Enter'&&PS()&&PS().paused)UI.pause();});
boot();const L=Object.keys(SONGS);$('b').innerHTML='<select id="d">'+DIFFS.map(d=>`<option>${d}</option>`).join('')+'</select>'+L.map(s=>`<button>${s}</button>`).join('')+'<label><input type="checkbox" id="a"> autoplay</label>';
function playSong(s,d,story){HX.PlayStatePlaylist.reset();HX.PlayStatePlaylist.isStoryMode=!!story;FG.switchState(()=>new HX.PlayState({targetSong:SONGS[s],targetDifficulty:d}));}
document.querySelectorAll('#b button').forEach(b=>b.onclick=()=>{unlock();b.blur();OPT.bot=$('a').checked;playSong(b.textContent,$('d').value);});
const go=()=>{if(TEST)window.READY=true;else requestAnimationFrame(loop);};
if(MAN.font)new FontFace('VCR',`url(${MAN.font})`).load().then(f=>{document.fonts.add(f);go();},go);else go();
