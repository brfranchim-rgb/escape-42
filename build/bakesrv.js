// node bakesrv.js <distRoot> <panoOut> [port]
const http = require('http'), fs = require('fs'), path = require('path');
const root = process.argv[2], out = process.argv[3], port = +process.argv[4] || 5174;
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.jpg': 'image/jpeg', '.json': 'application/json' };
http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  if (req.method === 'POST' && u.startsWith('/save/')) {
    const name = path.basename(u.slice(6));
    if (!/^[a-z0-9-]+\.jpg$/.test(name)) { res.writeHead(400); return res.end(); }
    const chunks = []; req.on('data', c => chunks.push(c));
    req.on('end', () => { fs.writeFileSync(path.join(out, name), Buffer.concat(chunks)); console.log('saved', name); res.writeHead(200); res.end('ok'); });
    return;
  }
  let p = path.join(root, u === '/' ? 'index.html' : u);
  if (!fs.existsSync(p) && fs.existsSync(p + '.html')) p += '.html';
  if (!p.startsWith(path.resolve(root)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(p).pipe(res);
}).listen(port, () => console.log('on', port));
