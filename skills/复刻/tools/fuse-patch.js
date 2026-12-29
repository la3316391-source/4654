const fs=require('fs'); const p=process.argv[2]; const apply=process.argv.includes('--apply');
const buf=fs.readFileSync(p); const sentinel=Buffer.from('dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX'); const i=buf.indexOf(sentinel);
if(i<0){console.log('fuse sentinel not found');process.exit(1)}
const ver=buf[i+32], count=buf[i+33]; const fuse=buf.subarray(i+34,i+34+count).toString('latin1');
console.log('sentinel',i,'version',ver,'count',count,'fuses',JSON.stringify(fuse),'fuse[4]=EnableEmbeddedAsarIntegrityValidation');
if(fuse[4]!=='1'){console.log('fuse[4] is not 1, nothing to do');process.exit(0)}
if(apply){buf[i+34+4]=0x30; fs.writeFileSync(p,buf); console.log('patched fuse[4]: 1 -> 0')} else console.log('dry-run; add --apply to patch');
