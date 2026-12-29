const fs=require('fs'), path=require('path');
const asar=process.argv[2], out=process.argv[3], unpacked=process.argv[4];
const buf=fs.readFileSync(asar);
const headerPickleSize=buf.readUInt32LE(4);
const jsonSize=buf.readUInt32LE(12);
const header=JSON.parse(buf.toString('utf8',16,16+jsonSize));
const base=8+headerPickleSize;
fs.mkdirSync(out,{recursive:true});
let files=0, skipped=0;
const fd=fs.openSync(asar,'r');
function walk(node, rel){
  for(const [name,ent] of Object.entries(node.files||{})){
    const p=path.join(rel,name);
    if(ent.files){ fs.mkdirSync(path.join(out,p),{recursive:true}); walk(ent,p); }
    else if(ent.link){ console.log('LINK',p,'->',ent.link); }
    else if(ent.unpacked || ent.offset===undefined){
      const src=path.join(unpacked,p);
      if(fs.existsSync(src)){ fs.mkdirSync(path.dirname(path.join(out,p)),{recursive:true}); fs.copyFileSync(src,path.join(out,p)); }
      else { console.log('UNPACKED-MISSING',p); }
      skipped++;
    }
    else {
      const dst=path.join(out,p);
      fs.mkdirSync(path.dirname(dst),{recursive:true});
      const off=base+Number(ent.offset), sz=ent.size;
      const b=Buffer.alloc(sz); fs.readSync(fd,b,0,sz,off);
      fs.writeFileSync(dst,b); files++;
      if(sz>200000 && !p.includes('node_modules')) console.log('BIG',sz,p);
    }
  }
}
walk(header,'');
console.log('extracted files:',files,'unpacked:',skipped,'base',base);
