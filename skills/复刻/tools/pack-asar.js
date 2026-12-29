const fs=require('fs'), path=require('path');
const src=process.argv[2], out=process.argv[3];
function walk(dir){
  const node={files:{}};
  const entries=fs.readdirSync(dir,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name));
  for(const e of entries){
    if(e.name==='.DS_Store') continue;
    const full=path.join(dir,e.name);
    if(e.isDirectory()) node.files[e.name]=walk(full);
    else if(e.isFile()) node.files[e.name]={size:fs.statSync(full).size};
  }
  return node;
}
const header=walk(src);
let offset=0; const chunks=[];
function assign(node, dir){
  for(const [name,ent] of Object.entries(node.files)){
    if(ent.files){ assign(ent, path.join(dir,name)); continue; }
    ent.offset=String(offset);
    const b=fs.readFileSync(path.join(dir,name));
    chunks.push(b); offset+=b.length;
  }
}
assign(header, src);
const json=Buffer.from(JSON.stringify(header),'utf8');
const pad=(4-(json.length%4))%4;
const jsonBuf=Buffer.concat([json, Buffer.alloc(pad,0x20)]);
const payloadSize=jsonBuf.length+4, headerPickleSize=payloadSize+4;
const head=Buffer.alloc(16);
head.writeUInt32LE(4,0); head.writeUInt32LE(headerPickleSize,4); head.writeUInt32LE(payloadSize,8); head.writeUInt32LE(jsonBuf.length,12);
fs.writeFileSync(out, Buffer.concat([head, jsonBuf, ...chunks]));
console.log('packed', out, 'files', chunks.length, 'bytes', 16+jsonBuf.length+offset, 'base', 8+headerPickleSize);
