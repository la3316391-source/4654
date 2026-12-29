// minimal asar extract/pack
const fs = require('fs'), path = require('path');
function readHeader(file) {
  const fd = fs.openSync(file, 'r');
  const b = Buffer.alloc(16); fs.readSync(fd, b, 0, 16, 0);
  const a = b.readUInt32LE(0), headerPickleSize = b.readUInt32LE(4), payloadSize = b.readUInt32LE(8), jsonSize = b.readUInt32LE(12);
  const jb = Buffer.alloc(jsonSize); fs.readSync(fd, jb, 0, jsonSize, 16);
  fs.closeSync(fd);
  return { header: JSON.parse(jb.toString('utf8')), dataOffset: 8 + headerPickleSize };
}
function extract(file, outdir) {
  const { header, dataOffset } = readHeader(file);
  const fd = fs.openSync(file, 'r');
  const walk = (node, rel) => {
    for (const [name, n] of Object.entries(node.files || {})) {
      const p = path.join(outdir, rel, name);
      if (n.files) { fs.mkdirSync(p, { recursive: true }); walk(n, path.join(rel, name)); }
      else if (n.link) { try { fs.symlinkSync(n.link, p); } catch (e) {} }
      else if (typeof n.size === 'number' && n.offset !== undefined) {
        fs.mkdirSync(path.dirname(p), { recursive: true });
        const buf = Buffer.alloc(n.size);
        if (n.size) fs.readSync(fd, buf, 0, n.size, dataOffset + Number(n.offset));
        fs.writeFileSync(p, buf);
        if (n.executable) { try { fs.chmodSync(p, 0o755); } catch (e) {} }
      }
    }
  };
  fs.mkdirSync(outdir, { recursive: true });
  walk(header, '');
  fs.closeSync(fd);
}
module.exports = { readHeader, extract };
if (require.main === module) {
  const [cmd, a, b] = process.argv.slice(2);
  if (cmd === 'extract') extract(a, b);
  else if (cmd === 'list') { const { header, dataOffset } = readHeader(a); console.log('dataOffset', dataOffset); console.log(JSON.stringify(header, null, 1).slice(0, 4000)); }
}
