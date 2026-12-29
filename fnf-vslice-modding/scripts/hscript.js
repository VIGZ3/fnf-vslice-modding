// Parser for the Haxe subset accepted by polymod/hscript -> AST. Fails on syntax errors just like the game.
'use strict';
class SErr extends Error{constructor(m,l){super(`line ${l}: ${m}`);this.line=l;}}
function lex(src){
  const T=[];let i=0,line=1;const n=src.length;const ops=['>>>=','...','<<=','>>=','>>>','??=','??','?.','=>','->','==','!=','<=','>=','&&','||','++','--','+=','-=','*=','/=','%=','|=','&=','^=','<<','>>','+','-','*','/','%','=','<','>','!','~','&','|','^','?'];
  while(i<n){const c=src[i];
    if(c==='\n'){line++;i++;continue;} if(/\s/.test(c)){i++;continue;}
    if(src.startsWith('//',i)){while(i<n&&src[i]!=='\n')i++;continue;}
    if(src.startsWith('/*',i)){const e=src.indexOf('*/',i+2);if(e<0)throw new SErr('unclosed comment',line);line+=src.slice(i,e).split('\n').length-1;i=e+2;continue;}
    if(c==='#'){const m=/^#(if|elseif|else|end)\b/.exec(src.slice(i,i+10));if(!m)throw new SErr('unknown directive',line);T.push({t:'pp',v:m[1],line});i+=m[0].length;continue;}
    let m=/^0x[0-9a-fA-F]+/.exec(src.slice(i,i+24))||/^(\d+(\.(?!\.)\d*)?|\.\d+)([eE][+-]?\d+)?/.exec(src.slice(i,i+40));
    if(m&&/[\d.]/.test(c)&&!(c==='.'&&!/\d/.test(src[i+1]))){T.push({t:'num',v:Number(m[0]),line});i+=m[0].length;continue;}
    if(/[A-Za-z_$]/.test(c)){const w=/^[A-Za-z_$][\w$]*/.exec(src.slice(i,i+200))[0];T.push({t:'id',v:w,line});i+=w.length;continue;}
    if(c==="'"||c==='"'){let j=i+1,s='',parts=[];const L=line;while(j<n&&src[j]!==c){if(src[j]==='\\'){const e=src[j+1];s+={n:'\n',t:'\t',r:'\r'}[e]??e;j+=2;continue;}
        if(c==="'"&&src[j]==='$'){if(src[j+1]==='$'){s+='$';j+=2;continue;}
          if(src[j+1]==='{'){let d=1,k=j+2;while(k<n&&d){if(src[k]==='{')d++;if(src[k]==='}')d--;k++;}parts.push(s,{code:src.slice(j+2,k-1)});s='';j=k;continue;}
          const w=/^[A-Za-z_]\w*/.exec(src.slice(j+1,j+80));if(w){parts.push(s,{code:w[0]});s='';j+=1+w[0].length;continue;}}
        if(src[j]==='\n')line++;s+=src[j++];}
      if(j>=n)throw new SErr('unclosed string',L);if(parts.length){parts.push(s);T.push({t:'interp',v:parts,line:L});}else T.push({t:'str',v:s,line:L});i=j+1;continue;}
    if('(){}[],;:.@'.includes(c)&&!src.startsWith('...',i)){T.push({t:'p',v:c,line});i++;continue;}
    const o=ops.find(o=>src.startsWith(o,i));if(o){T.push({t:'op',v:o,line});i+=o.length;continue;}
    throw new SErr(`unexpected character '${c}'`,line);}
  T.push({t:'eof',v:'',line});return T;}
const PREC=[['...'],['??'],['||'],['&&'],['==','!=','<','>','<=','>=','is'],['|','&','^'],['<<','>>','>>>'],['+','-'],['*','/'],['%']];
const ASSIGN=new Set(['=','+=','-=','*=','/=','%=','??=','|=','&=','^=','<<=','>>=','>>>=']);
class Parser{
  constructor(src,defs={}){this.T=this.pre(lex(src),defs);this.p=0;}
  pre(T,defs){const o=[];const st=[];for(let i=0;i<T.length;i++){const k=T[i];if(k.t!=='pp'){if(st.every(s=>s.on))o.push(k);continue;}
      const cond=()=>{let neg=false;while(T[i+1].v==='!'){neg=!neg;i++;}if(T[i+1].v==='('){let d=0;do{i++;if(T[i].v==='(')d++;if(T[i].v===')')d--;}while(d);return false;}i++;const r=!!defs[T[i].v];return neg?!r:r;};
      if(k.v==='if'){const c=cond();st.push({on:c,done:c});}else if(k.v==='elseif'){const c=cond(),s=st[st.length-1];s.on=!s.done&&c;s.done=s.done||c;}else if(k.v==='else'){const s=st[st.length-1];if(!s)throw new SErr('stray #else',k.line);s.on=!s.done;s.done=true;}else{if(!st.length)throw new SErr('stray #end',k.line);st.pop();}}
    if(st.length)throw new SErr('#if without #end',T[T.length-1].line);return o;}
  get k(){return this.T[this.p];} pk(n=1){return this.T[Math.min(this.p+n,this.T.length-1)];}
  err(m){throw new SErr(m+` (near "${this.k.v}")`,this.k.line);}
  is(v){return this.k.v===v&&this.k.t!=='str';} eat(v){if(this.is(v)){this.p++;return true;}return false;} need(v){if(!this.eat(v))this.err(`expected "${v}"`);} id(){if(this.k.t!=='id')this.err('expected an identifier');return this.T[this.p++].v;}
  module(){const m={pkg:null,imports:[],classes:[]};if(this.eat('package')){m.pkg=this.path();this.need(';');}
    while(this.k.t!=='eof'){if(this.is('import')||this.is('using')){this.p++;const line=this.k.line;const p=this.path();let as=null;if(this.eat('as'))as=this.id();this.need(';');m.imports.push({path:p,as,line});continue;}
      this.meta();while(this.is('private')||this.is('final')||this.is('extern'))this.p++;
      if(this.eat('class')){m.classes.push(this.cls());continue;} if(this.is('typedef')||this.is('enum')||this.is('interface')){this.err('unchecked declaration: '+this.k.v);} this.err('unexpected declaration');}
    return m;}
  meta(){while(this.is('@')){this.p++;this.eat(':');this.id();if(this.eat('(')){let d=1;while(d){if(this.is('('))d++;if(this.is(')'))d--;this.p++;}}}}
  path(){let s=this.id();while(this.eat('.')){s+='.'+(this.is('*')?(this.p++,'*'):this.id());}return s;}
  type(){let t;if(this.eat('(')){const a=[];while(!this.eat(')')){a.push(this.type());this.eat(',');}t='('+a+')';}else if(this.is('{')){let d=0;do{if(this.is('{'))d++;if(this.is('}'))d--;this.p++;}while(d);t='{}';}else{this.eat('?');t=this.path();if(this.eat('<')){let d=1;while(d){if(this.is('<'))d++;if(this.is('>'))d--;if(this.is('>>')){d-=2;}this.p++;}}}
    if(this.eat('->'))t+='->'+this.type();return t;}
  cls(){const c={name:this.id(),line:this.k.line,ext:null,fields:[]};if(this.eat('extends'))c.ext=this.type();while(this.eat('implements'))this.type();this.need('{');
    while(!this.eat('}')){this.meta();const acc=new Set();while(['public','private','static','override','inline','final','dynamic'].includes(this.k.v)&&!(this.is('final')&&this.pk().t==='id'&&!['function','var'].includes(this.pk().v)&&!['public','private','static','override','inline'].includes(this.pk().v))){acc.add(this.k.v);this.p++;}
      const line=this.k.line;
      if(this.eat('function')){const name=this.id();const f=this.fn(line);c.fields.push({kind:'fn',name,acc,line,...f});}
      else if(this.eat('var')||this.eat('final')){const name=this.id();let get=null;if(this.eat('(')){get=[this.id()];this.need(',');get.push(this.id());this.need(')');}let ty=null,init=null;if(this.eat(':'))ty=this.type();if(this.eat('='))init=this.expr();this.need(';');c.fields.push({kind:'var',name,acc,line,ty,init,get});}
      else this.err('unexpected class member');}
    return c;}
  args(){const a=[];this.need('(');while(!this.eat(')')){const opt=this.eat('?');const n=this.id();let ty=null,d=null;if(this.eat(':'))ty=this.type();if(this.eat('='))d=this.expr();a.push({n,opt,d,ty});if(!this.is(')'))this.need(',');}return a;}
  fn(line){const args=this.args();if(this.eat(':'))this.type();const body=this.expr();if(body.k!=='block')this.eat(';');return{args,body,line};}
  stmt(){const e=this.expr();if(!this.eat(';')){if(!this.blockish(e)&&!this.is('}'))this.err('missing ";"');}return e;}
  blockish(e){return['block','if','for','while','switch','try'].includes(e.k)&&(e.k!=='if'||this.blockish(e.b||e.a)||true)||(e.k==='fn'&&this.blockish(e.body))||(e.k==='obj'&&false);}
  expr(){const l=this.k.line;const e=this.expr0();if(e.line===undefined)e.line=l;return e;}
  expr0(){if(this.k.t==='id')switch(this.k.v){
      case'var':case'final':{this.p++;const d=[];do{const n=this.id();let ty=null,i=null;if(this.eat(':'))ty=this.type();if(this.eat('='))i=this.expr();d.push({n,i,ty});}while(this.eat(','));return{k:'var',d};}
      case'if':{this.p++;this.need('(');const c=this.expr();this.need(')');const a=this.expr();let b=null;const s=this.p;const semi=this.eat(';');if(this.eat('else'))b=this.expr();else this.p=s;return{k:'if',c,a,b};}
      case'for':{this.p++;this.need('(');const v=this.id();let v2=null;if(this.eat('=>'))v2=this.id();this.need('in');const it=this.expr();this.need(')');const b=this.expr();return{k:'for',v,v2,it,b};}
      case'while':{this.p++;this.need('(');const c=this.expr();this.need(')');return{k:'while',c,b:this.expr()};}
      case'do':{this.p++;const b=this.expr();this.eat(';');this.need('while');this.need('(');const c=this.expr();this.need(')');return{k:'while',c,b,post:true};}
      case'return':{this.p++;return{k:'return',e:(this.is(';')||this.is('}'))?null:this.expr()};}
      case'break':this.p++;return{k:'break'};case'continue':this.p++;return{k:'continue'};case'throw':this.p++;return{k:'throw',e:this.expr()};
      case'try':{this.p++;const b=this.expr();this.eat(';');this.need('catch');this.need('(');const v=this.id();if(this.eat(':'))this.type();this.need(')');return{k:'try',b,v,c:this.expr()};}
      case'switch':{this.p++;const e=this.expr();this.need('{');const cs=[];let def=null;while(!this.eat('}')){if(this.eat('default')){this.need(':');def=this.caseBody();}else{this.need('case');const vs=[this.cv()];while(this.eat(',')||this.eat('|'))vs.push(this.cv());let g=null;if(this.eat('if')){this.need('(');g=this.expr();this.need(')');}this.need(':');cs.push({vs,g,b:this.caseBody()});}}return{k:'switch',e,cs,def};}
    }
    return this.assign();}
  cv(){return this.bin(6);}
  caseBody(){const s=[];const line=this.k.line;while(!this.is('case')&&!this.is('default')&&!this.is('}'))s.push(this.stmt());return{k:'block',s,line};}
  assign(){const a=this.tern();if(this.k.t==='op'&&ASSIGN.has(this.k.v)){const o=this.T[this.p++].v;if(!['id','field','idx'].includes(a.k))this.err('invalid assignment');return{k:'assign',o,a,b:this.expr()};}
    if(this.is('=>')){this.p++;return{k:'arrow',a,b:this.expr()};} return a;}
  tern(){const c=this.bin(0);if(this.eat('?')){const a=this.expr();this.need(':');return{k:'tern',c,a,b:this.expr()};}return c;}
  bin(l){if(l>=PREC.length)return this.un();let a=this.bin(l+1);while((this.k.t==='op'||this.k.v==='is')&&PREC[l].includes(this.k.v)){const line=this.k.line,o=this.T[this.p++].v;if(o==='is'){a={k:'is',a,ty:this.type(),line};continue;}a={k:'bin',o,a,b:this.bin(l+1),line};}return a;}
  un(){const l=this.k.line;if(this.k.t==='op'&&['!','-','~','++','--'].includes(this.k.v)){const o=this.T[this.p++].v;return{k:'un',o,e:this.un(),pre:true,line:l};}return this.post(this.prim());}
  call(){const a=[];while(!this.eat(')')){a.push(this.expr());if(!this.is(')'))this.need(',');}return a;}
  post(e){for(;;){const line=this.k.line;if(this.is('.')){this.p++;e={k:'field',e,f:this.id(),line};}else if(this.is('?.')){this.p++;e={k:'field',e,f:this.id(),q:true,line};}else if(this.is('(')){this.p++;e={k:'call',e,a:this.call(),line};}else if(this.is('[')){this.p++;const i=this.expr();this.need(']');e={k:'idx',e,i,line};}else if(this.is('++')||this.is('--')){e={k:'un',o:this.T[this.p++].v,e,pre:false,line};}else return e;}}
  prim(){const k=this.k,line=k.line;if(k.t==='num'){this.p++;return{k:'num',v:k.v,line};}if(k.t==='str'){this.p++;return{k:'str',v:k.v,line};}
    if(k.t==='interp'){this.p++;return{k:'interp',ps:k.v.map(x=>typeof x==='string'?x:new Parser(x.code+';').expr()),line};}
    if(this.is('(')){const s=this.p;let d=0,j=s;do{if(this.T[j].v==='('&&this.T[j].t!=='str')d++;if(this.T[j].v===')'&&this.T[j].t!=='str')d--;j++;}while(d&&j<this.T.length);if(this.T[j].v==='->'){const args=this.args();this.need('->');return{k:'fn',args,body:this.expr(),line};}
      this.p++;const e=this.expr();if(this.eat(':'))this.type();this.need(')');return{k:'par',e,line};}
    if(this.is('[')){this.p++;if(this.is('for')){const e=this.expr();this.need(']');return{k:'compr',e,line};}const a=[];let map=false;while(!this.eat(']')){const e=this.expr();if(e.k==='arrow')map=true;a.push(e);if(!this.is(']'))this.need(',');}return map?{k:'map',a,line}:{k:'arr',a,line};}
    if(this.is('{')){this.p++;if(this.is('}')){this.p++;return{k:'obj',f:[],line,empty:true};}if((this.k.t==='id'||this.k.t==='str')&&this.pk().v===':'&&this.pk().t==='p'){const f=[];while(!this.eat('}')){const n=this.k.v;this.p++;this.need(':');f.push([n,this.expr()]);if(!this.is('}'))this.need(',');}return{k:'obj',f,line};}
      const s=[];while(!this.eat('}'))s.push(this.stmt());return{k:'block',s,line};}
    if(k.t==='id'){if(k.v==='function'){this.p++;let name=null;if(this.k.t==='id')name=this.id();const f=this.fn(line);return{k:'fn',name,args:f.args,body:f.body,line};}
      if(k.v==='new'){this.p++;const c=this.type();this.need('(');return{k:'new',c,a:this.call(),line};}
      if(k.v==='cast'){this.p++;if(this.eat('(')){const e=this.expr();if(this.eat(','))this.type();this.need(')');return{k:'par',e,line};}return this.expr();}
      if(k.v==='untyped'||k.v==='inline'){this.p++;return this.prim();}
      if(this.pk().v==='->'){this.p+=2;return{k:'fn',args:[{n:k.v}],body:this.expr(),line};}
      if(['case','default','else','catch','in','class','import'].includes(k.v))this.err('unexpected keyword');
      this.p++;return{k:'id',v:k.v,line};}
    this.err('unexpected expression');}
}
module.exports={lex,Parser,SErr};
