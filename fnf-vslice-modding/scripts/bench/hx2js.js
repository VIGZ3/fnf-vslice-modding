// Translates the mod's .hxc files to JS so the test bench/web demo can run them (the same scripts the game loads).
const fs=require('fs'),path=require('path'),{Parser}=require('../hscript.js');
const GLOB=new Set('trace Math Std Array String StringTools Assets Paths Preferences Constants FlxG'.split(' '));
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):e.name.endsWith('.hxc')?[path.join(d,e.name)]:[]);
function build(dir){
  const mods=walk(dir).sort().map(f=>({f,m:new Parser(fs.readFileSync(f,'utf8')).module()}));const SC={};mods.forEach(x=>x.m.classes.forEach(c=>SC[c.name]=c));let out='';
  for(const{f,m}of mods){const imp=new Set(m.imports.map(i=>i.as||i.path.split('.').pop()));
    for(const c of m.classes){const own={};c.fields.forEach(q=>own[q.name]=q);const sup=c.ext?c.ext.split('<')[0].split('.').pop():null;
      const J=JSON.stringify;
      const id=(n,S)=>{if(S[n])return S[n]===1?n:S[n];if(own[n])return own[n].acc.has('static')?`HX.${c.name}.${n}`:`this.${n}`;if(n==='this')return'this';if(n==='null'||n==='true'||n==='false')return n;if(imp.has(n)||GLOB.has(n)||SC[n])return n==='Math'?'Math':`HX.${n}`;return`this.${n}`;};
      const ex=(e,S)=>{switch(e.k){
        case'num':return String(e.v);case'str':return J(e.v);case'interp':return'(""+'+e.ps.map(p=>typeof p==='string'?J(p):`(${ex(p,S)})`).join('+')+')';
        case'id':return id(e.v,S);case'par':return`(${ex(e.e,S)})`;case'field':return(e.e.k==='id'&&e.e.v==='super'?'super':ex(e.e,S))+(e.q?'?.':'.')+e.f;
        case'call':if(e.e.k==='id'&&e.e.v==='super')return`super(${e.a.map(a=>ex(a,S)).join(',')})`;return ex(e.e,S)+`(${e.a.map(a=>ex(a,S)).join(',')})`;
        case'idx':return`${ex(e.e,S)}[${ex(e.i,S)}]`;case'new':return`new ${id(e.c.split('<')[0].split('.').pop(),S)}(${e.a.map(a=>ex(a,S)).join(',')})`;
        case'map':return'({})';case'arr':return`[${e.a.map(a=>ex(a,S)).join(',')}]`;case'obj':return`{${e.f.map(([n,v])=>J(n)+':'+ex(v,S)).join(',')}}`;
        case'bin':return`(${ex(e.a,S)} ${e.o} ${ex(e.b,S)})`;case'un':return e.pre?`${e.o}${ex(e.e,S)}`:`${ex(e.e,S)}${e.o}`;case'tern':return`(${ex(e.c,S)}?${ex(e.a,S)}:${ex(e.b,S)})`;case'is':return`HX.Std.isOfType(${ex(e.a,S)},${id(e.ty.split('.').pop(),S)})`;
        case'assign':return`${ex(e.a,S)} ${e.o} ${ex(e.b,S)}`;
        case'fn':{const N=Object.create(S);e.args.forEach(a=>N[a.n]=1);return`((${e.args.map(a=>a.n+(a.d?'='+ex(a.d,S):'')).join(',')})=>${e.body.k==='block'?st(e.body,N):'{'+(e.body.k==='return'?st(e.body,N):'return '+ex(e.body,N)+';')+'}'})`;}
        default:throw new Error(`${path.basename(f)}:${e.line} not translatable as an expression: ${e.k}`);}};
      const bl=(e,S)=>e.k==='block'?st(e,S):'{'+st(e,Object.create(S))+'}';
      const st=(e,S)=>{switch(e.k){
        case'block':{const N=Object.create(S);return'{'+e.s.map(q=>st(q,N)).join('\n')+'}';}
        case'var':return e.d.map(d=>{const v=d.i?ex(d.i,S):'null';S[d.n]=1;return`let ${d.n}=${v};`;}).join('');
        case'if':return`if(${ex(e.c,S)})${bl(e.a,S)}${e.b?'else '+(e.b.k==='if'?st(e.b,S):bl(e.b,S)):''}`;
        case'for':{const N=Object.create(S);N[e.v]=1;if(e.it.k==='bin'&&e.it.o==='...')return`for(let ${e.v}=${ex(e.it.a,S)},$n=${ex(e.it.b,S)};${e.v}<$n;${e.v}++)${bl(e.b,N)}`;return`for(const ${e.v} of [...${ex(e.it,S)}])${bl(e.b,N)}`;}
        case'while':return`while(${ex(e.c,S)})${bl(e.b,S)}`;case'return':return e.e?`return ${ex(e.e,S)};`:'return;';case'break':return'break;';case'continue':return'continue;';case'throw':return`throw ${ex(e.e,S)};`;
        case'try':return`try${bl(e.b,S)}catch(${e.v})${bl(e.c,Object.assign(Object.create(S),{[e.v]:1}))}`;
        case'switch':{const v='$s'+(st.n=(st.n||0)+1);let o=`{const ${v}=${ex(e.e,S)};`;o+=e.cs.map(q=>`if(${q.vs.map(z=>`${v}==${ex(z,S)}`).join('||')})${st(q.b,S)}`).join('else ');if(e.def)o+=(e.cs.length?'else ':'')+st(e.def,S);return o+'}';}
        default:return ex(e,S)+';';}};
      let body='';for(const q of c.fields){const s=q.acc.has('static')?'static ':'';if(q.kind==='var')body+=`${s}${q.name}=${q.init?ex(q.init,{}):'null'};\n`;else{const S={};q.args.forEach(a=>S[a.n]=1);const ar=q.args.map(a=>a.n+(a.d?'='+ex(a.d,{}):'')).join(',');let b=q.body.k==='block'?st(q.body,S):`{${st(q.body,S)}}`;body+=q.name==='new'?`constructor(${ar})${b}\n`:`${s}${q.name}(${ar})${b}\n`;}}
      out+=`HX.${c.name}=class ${c.name}${sup?` extends ${id(sup,{})}`:''}{\n${body}};HX.$scripts.push(HX.${c.name});\n`;}}
  return out;}
module.exports={build};
if(require.main===module)console.log(build(process.argv[2]));
