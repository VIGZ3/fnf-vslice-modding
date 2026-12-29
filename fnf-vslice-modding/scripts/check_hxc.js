// Static check of .hxc scripts against the game's real source code.
// Usage: FNF_SRC=<folder with the funkin, flixel and flixel-addons clones> node check_hxc.js <mod>/scripts
const fs=require('fs'),path=require('path'),{Parser}=require('./hscript.js');
const walk=(d,x)=>fs.existsSync(d)?fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name),x):e.name.endsWith(x)?[path.join(d,e.name)]:[]):[];
const SRC=process.env.FNF_SRC||'./fnf';const ROOTS=[SRC+'/funkin/source',SRC+'/flixel',SRC+'/flixel-addons'];
const C={},BY={},ALL=new Set();
for(const r of ROOTS)for(const f of walk(r,'.hx')){let s=fs.readFileSync(f,'utf8').replace(/\/\*[\s\S]*?\*\//g,'').replace(/^\s*\/\/.*$/gm,'');const pkg=(/^\s*package\s+([\w.]*)\s*;/m.exec(s)||[])[1]||'';
  const re=/^\s*(?:@[^\n]*\n\s*)*(?:private\s+|final\s+|extern\s+|@:\w+(?:\([^)]*\))?\s+)*(class|abstract|enum abstract|enum|interface|typedef)\s+(\w+)/gm;let m,pos=[];while((m=re.exec(s)))pos.push([m.index,m[1],m[2]]);
  pos.forEach(([i,kind,name],k)=>{const body=s.slice(i,k+1<pos.length?pos[k+1][0]:s.length);const ext=(/extends\s+([\w.]+)/.exec(body.slice(0,400).split('{')[0])||[])[1];const td=kind==='typedef'?(/=\s*([\w.]+)\s*(?:<|;)/.exec(body.slice(0,200))||[])[1]:null;const F={};if(/@:build\([^)]*Registry|@:autoBuild|DefaultRegistryImpl|buildRegistry/.test(s))F.instance=1;for(const q of body.matchAll(/(?:^|\s)(?:var|function|final)\s+(\w+)/g))F[q[1]]=1;for(const q of body.matchAll(/^\s*\??(\w+)\s*:/gm))F[q[1]]=1;if(kind.includes('enum'))for(const q of body.matchAll(/^\s*(\w+)\s*(?:\(|;)/gm))F[q[1]]=1;for(const n in F)ALL.add(n);const full=(pkg?pkg+'.':'')+name;const mod=(pkg?pkg+'.':'')+path.basename(f,'.hx')+'.'+name;const o={name,full,ext:ext||td,F,kind,file:f};C[full]=o;C[mod]=C[mod]||o;(BY[name]=BY[name]||[]).push(o);});}
for(const n of 'length push pop shift unshift remove concat join indexOf contains sort map filter copy iterator keys exists get set clear substr substring split charAt toUpperCase toLowerCase startsWith endsWith replace trim int float parseInt parseFloat isOfType string random sin cos tan abs min max floor ceil round sqrt pow exp log PI atan2 x y width height insert reverse slice splice find lastIndexOf charCodeAt'.split(' '))ALL.add(n);
const GLOB=new Set('trace Math Std Array String Int Float Bool Dynamic StringTools Assets Paths Preferences Constants FlxG null true false this super Reflect Type Date Lambda Map'.split(' '));
const chain=c=>{const o=[];let s=0;while(c&&s++<20){o.push(c);c=c.ext?(BY[c.ext.split('.').pop()]||[])[0]:null;}return o;};
let errs=0,nf=0;const E=(f,l,m)=>{errs++;console.log(`✗ ${path.basename(f)}:${l} ${m}`);};
const files=process.argv.slice(2).flatMap(d=>walk(d,'.hxc'));if(!fs.existsSync(ROOTS[0])){console.log('Cannot find '+ROOTS[0]+'. Checking syntax only. Clone FunkinCrew/Funkin as "funkin" and set FNF_SRC.');}
const mods=files.flatMap(f=>{try{return[[f,new Parser(fs.readFileSync(f,'utf8')).module()]];}catch(e){E(f,0,'syntax: '+e.message);return[];}});
if(!fs.existsSync(ROOTS[0])){console.log(`${mods.length} scripts, ${errs} syntax errors`);process.exit(errs?1:0);}const SC={};for(const[,m]of mods)for(const c of m.classes)SC[c.name]=c;
for(const n in SC)for(const q of SC[n].fields)ALL.add(q.name);['scriptInit','instance'].forEach(n=>ALL.add(n));
const EVT=C['funkin.modding.events.ScriptEvent'];
for(const[f,m]of mods){nf++;const imp={};for(const i of m.imports){const n=i.path.split('.').pop();const c=C[i.path];imp[i.as||n]=c||{F:{},name:n,unk:true};if(!c&&!/^(openfl|lime|haxe)\./.test(i.path)&&!SC[n])E(f,i.line,`unknown import: ${i.path}`);if(/^(sys|cpp|Sys|polymod|hscript|io)\b/.test(i.path))E(f,i.line,'import forbidden by the game: '+i.path);}
  for(const c of m.classes){const sup=c.ext?c.ext.split('<')[0].split('.').pop():null;let base=[];const own={};let cc=c,g=0;while(cc&&g++<9){for(const q of cc.fields)own[q.name]=q;const s=cc.ext?cc.ext.split('<')[0].split('.').pop():null;if(s&&SC[s])cc=SC[s];else{if(s){const r=imp[s]&&!imp[s].unk?imp[s]:(BY[s]||[])[0];if(!r)E(f,c.line,`unknown parent class ${s}`);if(!imp[s]&&!SC[s])E(f,c.line,`missing import for ${s}`);base=chain(r);}cc=null;}}
    const inh=n=>base.some(b=>b.F[n]);
    for(const q of c.fields){if(q.kind==='var'&&!q.acc.has('static')&&inh(q.name))E(f,q.line,`"${q.name}" already exists in the parent class: polymod does not allow redefining variables`);if(q.kind==='fn'&&q.acc.has('override')&&!inh(q.name)&&!(sup&&SC[sup]))E(f,q.line,`override of a function that does not exist: ${q.name}`);if(q.kind==='fn'&&!q.acc.has('override')&&inh(q.name)&&q.name!=='new')console.log(`· ${path.basename(f)}:${q.line} ${q.name} overrides without "override" (valid, but be explicit)`);}
    const vis=(e,S)=>{if(!e||typeof e!=='object')return;if(Array.isArray(e)){e.forEach(q=>vis(q,S));return;}
      switch(e.k){case'block':{const N=Object.create(S);e.s.forEach(q=>vis(q,N));return;}
        case'var':for(const d of e.d){vis(d.i,S);S[d.n]=1;}return;
        case'for':{vis(e.it,S);const N=Object.create(S);N[e.v]=1;if(e.v2)N[e.v2]=1;vis(e.b,N);return;}
        case'fn':{if(e.name)S[e.name]=1;const N=Object.create(S);e.args.forEach(a=>{N[a.n]=1;vis(a.d,S);});vis(e.body,N);return;}
        case'try':{vis(e.b,Object.create(S));const N=Object.create(S);N[e.v]=1;vis(e.c,N);return;}
        case'switch':vis(e.e,S);for(const q of e.cs){q.vs.forEach(v=>{if(v.k==='id'&&!S[v.v]&&!own[v.v]&&!inh(v.v)&&!imp[v.v])return;vis(v,S);});vis(q.b,Object.create(S));}vis(e.def,Object.create(S));return;
        case'id':{const n=e.v;if(S[n]||own[n]||inh(n)||imp[n]||GLOB.has(n)||SC[n])return;E(f,e.line||c.line,`unknown identifier: ${n}`);return;}
        case'field':{vis(e.e,S);const n=e.f;if(e.e.k==='id'&&!S[e.e.v]&&!own[e.e.v]){const q=imp[e.e.v]&&!imp[e.e.v].unk?imp[e.e.v]:({FlxG:C['flixel.FlxG'],Paths:C['funkin.Paths'],Preferences:C['funkin.Preferences'],Constants:C['funkin.util.Constants'],Assets:C['funkin.Assets']})[e.e.v];if(q&&!chain(q).some(b=>b.F[n])&&!['scriptInit','init','listScriptClasses','instance'].includes(n)){E(f,e.line,`${q.full} has no "${n}"`);return;}if(SC[e.e.v]&&!SC[e.e.v].fields.some(z=>z.name===n))E(f,e.line,`${e.e.v} has no "${n}"`);}
          if(e.e.k==='id'&&(e.e.v==='this'||e.e.v==='super')&&!own[n]&&!inh(n)){E(f,e.line,`${e.e.v}.${n} does not exist`);return;}
          if(!ALL.has(n)&&!own[n]&&!OBJ.has(n))E(f,e.line,`field ".${n}" does not appear in any game class`);return;}
        case'new':vis(e.a,S);{const n=e.c.split('<')[0].split('.').pop();if(!imp[n]&&!SC[n]&&!GLOB.has(n))E(f,e.line,`new ${n}: missing import`);}return;
        case'obj':e.f.forEach(q=>vis(q[1],S));return;
        default:for(const k in e)if(k!=='line'&&typeof e[k]==='object')vis(e[k],S);}};
    const OBJ=new Set();(function o(e){if(!e||typeof e!=='object')return;if(e.k==='obj')e.f.forEach(q=>OBJ.add(q[0]));for(const k in e)if(typeof e[k]==='object')o(e[k]);})(c.fields.map(q=>({a:q.init,b:q.body})));
    for(const q of c.fields){if(q.kind==='var')vis(q.init,{});else{const S={};q.args.forEach(a=>{S[a.n]=1;if(own[a.n]&&own[a.n].kind==='var')E(f,q.line,`argument "${a.n}" of ${q.name} shadows a class field (hscript shares scope)`);});vis(q.body,S);
        if(/^(on[A-Z]|update$|create$|beatHit$|stepHit$|buildStage$)/.test(q.name)&&inh(q.name)&&!JSON.stringify(q.body).includes('"super"')&&!['handleEvent'].includes(q.name))console.log(`· ${path.basename(f)}:${q.line} ${q.name} does not call super.${q.name}()`);}}
  }}
console.log(`${nf} scripts, ${errs} errors`);process.exit(errs?1:0);
