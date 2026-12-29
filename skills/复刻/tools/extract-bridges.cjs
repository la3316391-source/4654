const fs=require('fs');
const c=fs.readFileSync('work/doucaishen_src/app_asar/preload.cjs','utf8');
const bridges={};
function methods(body){ return [...new Set([...body.matchAll(/^  ([A-Za-z0-9_]+)\s*[:(]/gm)].map(m=>m[1]))]; }
for(const m of c.matchAll(/(?:const|let|var)\s+([A-Za-z0-9_]+Bridge)\s*=\s*Object\.freeze\(\{([\s\S]*?)\n\}\)/g)){
  const name=m[1].replace(/Bridge$/,''); let win=name;
  if(name==='keywordCenter') win='keywordCenter';
  bridges['electron'+win.charAt(0).toUpperCase()+win.slice(1)]=methods(m[2]);
}
// map variable names to exposed window names
const exposes=[...c.matchAll(/exposeBridge\('([A-Za-z0-9_]+)',\s*([A-Za-z0-9_]+)\)/g)].map(m=>[m[1],m[2]]);
const map={}; for(const [w,v] of exposes) map[w]=v;
const out={};
for(const [w,v] of Object.entries(map)){
  if(v.startsWith('{')) { // inline object (matched earlier separately)
    continue;
  }
  const varName=v;
  let name=varName.replace(/Bridge$/,'');
  out[w]=bridges['electron'+name.charAt(0).toUpperCase()+name.slice(1)]||bridges[w]||[];
}
// inline exposeBridge('x', Object.freeze({...})) 
for(const m of c.matchAll(/exposeBridge\('([A-Za-z0-9_]+)',\s*Object\.freeze\(\{([\s\S]*?)\n\}\)\)/g)){ out[m[1]]=methods(m[2]); }
fs.writeFileSync('work/mirror/bridges.json', JSON.stringify(out,null,2));
for(const [k,v] of Object.entries(out)) console.log(k, '=>', v.join(', '));
