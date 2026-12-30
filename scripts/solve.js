const fs=require('fs'), vm=require('vm');
const code=fs.readFileSync('challenge.js','utf8');
const cfg=JSON.parse(process.argv[2]);
const cookies=[];
let cookieStr='';
const _u=new URL(cfg.href||'https://www.zxxk.com/soft/56373386.html');
const loc={host:_u.host,protocol:_u.protocol,href:_u.href,reload:()=>{}};
const document={
  getElementById:(id)=>({value: id==='parm_0'?String(cfg.p0):String(cfg.p1)}),
  documentElement:{clientWidth:cfg.w,clientHeight:cfg.h},
  location:loc,
  get cookie(){return cookieStr;},
  set cookie(v){cookies.push(v.split(';')[0]); cookieStr+='; '+v;}
};
const window={location:loc};
const sandbox={document,window,location:loc,console:{log:()=>{}},escape,Date,Math,parseInt,String,Number,Object,Array,JSON};
vm.createContext(sandbox);
vm.runInContext(code,sandbox);
sandbox.check();
const out={};
for(const c of cookies){const i=c.indexOf('='); out[c.slice(0,i)]=c.slice(i+1);}
console.log(JSON.stringify(out));
