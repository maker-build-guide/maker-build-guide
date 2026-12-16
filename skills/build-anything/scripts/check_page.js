// check_page.js: runs a built guide page's own script without a browser (a stand-in for the 3D library) and prints the problems the page found
// in its drawing: wire ends between holes, two wires in one hole, a wire into a leg's hole or under a board. Usage: node check_page.js page.html
const fs=require('fs'); const file=process.argv[2]; const html=fs.readFileSync(file,'utf8');
const spec=(html.match(/<script id="spec" type="application\/json">([\s\S]*?)<\/script>/)||[])[1]||'{}';
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]; const js=scripts.map(m=>m[1]).filter(j=>j.includes('SPEC')).pop();
function anyProxy(name){ const f=function(){}; return new Proxy(f,{ get(t,k){ if(k===Symbol.toPrimitive) return ()=>1; if(k==='length'||k==='name') return anyProxy('n'); if(k==='width') return 100; if(k==='then') return undefined; if(!(k in t)) t[k]=anyProxy(name+'.'+String(k)); return t[k]; }, set(t,k,v){ t[k]=v; return true; }, apply(){ return anyProxy(name+'()'); }, construct(){ return anyProxy('new '+name); } }); }
const els={}, handlers={}; const subs=[];
function mkEl(id){ const kids=[]; const e={id, classList:{_s:new Set(),add(c){this._s.add(c)},remove(c){this._s.delete(c)},contains(c){return this._s.has(c)}}, style:{}, children:kids, _t:'', value:'', className:'', disabled:false, hidden:false, attrs:{}, parentNode:{hidden:true}, files:[],
  appendChild(c){kids.push(c);return c;}, insertBefore(c){kids.unshift(c);return c;}, setAttribute(k,v){this.attrs[k]=v;}, getAttribute(k){return this.attrs[k];}, addEventListener(ev,fn){ handlers[id+':'+ev]=fn; }, clientWidth:390, clientHeight:500, getContext(){ return anyProxy('c'); }, focus(){}, select(){} };
  Object.defineProperty(e,'textContent',{get(){return this._t;}, set(v){ this._t=v; if(id==='subtext'&&v) subs.push(v); }}); Object.defineProperty(e,'innerHTML',{set(v){ this._t=''; }, get(){ return ''; }}); return e; }
global.document={ title:'', getElementById(id){ if(!els[id]){ els[id]=mkEl(id); if(id==='spec') els[id]._t=spec; } return els[id]; }, createElement(t){ return mkEl(t); }, createElementNS(n,t){ return mkEl(t); }, createTextNode(t){ return {text:t}; }, addEventListener(){} };
const spoke=[]; const tts={ speak(t){ spoke.push(t); return new Promise(r=>setTimeout(r,2)); }, stop(){} };
global.navigator={}; global.window={ matchMedia(){ return {matches:false}; }, addEventListener(){}, devicePixelRatio:2, THREE:anyProxy('THREE'), claude:{ use(n){ return Promise.resolve(n==='tts'?tts:null); } } };
global.matchMedia=window.matchMedia; global.THREE=window.THREE; global.performance={now:()=>0};
let raf=null; global.requestAnimationFrame=(f)=>{ raf=f; };
const realST=setTimeout; global.setTimeout=(f,ms)=>realST(f,Math.min(ms||0,30)/10);
try{ eval(js); }catch(e){ console.log(JSON.stringify({runtime: String(e && e.message || e)})); process.exit(0); }
(async()=>{ await new Promise(r=>realST(r,30)); const t=(els.specerr&&els.specerr._t)||''; const list=t.split('\n').filter(l=>l.startsWith('- ')).map(l=>l.slice(2)); console.log(JSON.stringify({errors: [...new Set(list)]})); process.exit(0); })();
