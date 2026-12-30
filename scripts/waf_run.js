const fs=require('fs'), vm=require('vm');
const render=fs.readFileSync('renderdata.txt','utf8');
const scripts=[0,1].map(i=>fs.readFileSync('waf_script_'+i+'.js','utf8'));
const cookies={};
const doc={};
const _u=new URL(process.argv[2]||'https://www.zxxk.com/soft/56373386.html');
const loc={href:_u.href,protocol:_u.protocol,host:_u.host,hostname:_u.hostname,pathname:_u.pathname,search:_u.search,hash:_u.hash,reload:()=>{console.error('reload');},replace:()=>{},assign:()=>{}};
const document={
  getElementById:(id)=> id==='renderData' ? {innerHTML:render} : {innerHTML:'',value:''},
  get cookie(){return Object.entries(cookies).map(([k,v])=>k+'='+v).join('; ');},
  set cookie(v){const p=v.split(';')[0];const i=p.indexOf('=');cookies[p.slice(0,i)]=p.slice(i+1);console.error('cookie set',p.slice(0,i));},
  location:loc, referrer:'', documentElement:{}, body:{}, head:{appendChild:()=>{}},
  createElement:()=>({style:{},appendChild:()=>{},setAttribute:()=>{},getElementsByTagName:()=>[]}),
  getElementsByTagName:()=>[], querySelector:()=>null, querySelectorAll:()=>[],
  addEventListener:()=>{}, cookie2:''
};
const timers=[];
const sandbox={
  document, location:loc, navigator:{userAgent:'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36',platform:'Linux armv8l',language:'zh-CN'},
  console:{log:()=>{},error:()=>{},warn:()=>{},info:()=>{}},
  setTimeout:(f,t)=>{timers.push(f);return 1;}, setInterval:(f,t)=>{timers.push(f);return 2;}, clearTimeout:()=>{}, clearInterval:()=>{},
  escape, unescape, encodeURIComponent, decodeURIComponent, encodeURI, decodeURI, parseInt, parseFloat, isNaN, Date, Math, String, Number, Object, Array, JSON, RegExp, Error, Function,
  atob:s=>Buffer.from(s,'base64').toString('binary'), btoa:s=>Buffer.from(s,'binary').toString('base64'),
  XMLHttpRequest:function(){this.open=()=>{};this.send=()=>{};this.setRequestHeader=()=>{};},
};
sandbox.window=sandbox; sandbox.self=sandbox; sandbox.top=sandbox; sandbox.parent=sandbox; sandbox.globalThis=sandbox;
vm.createContext(sandbox);
for(const s of scripts){
  try{ vm.runInContext(s,sandbox,{timeout:5000}); }catch(e){ console.error('ERR', e.message); }
}
// drain timers
let guard=0;
while(timers.length && guard++<50){ try{ timers.shift()(); }catch(e){ console.error('timer ERR',e.message);} }
console.log(JSON.stringify(cookies));
