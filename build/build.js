// Gera ../dist a partir de ../src/index.html:
//  - converte os scripts embutidos para JavaScript antigo (navegadores de TV, Chromium 38+)
//  - troca o three.js da CDN por uma cópia convertida (three.r128.es5.js)
//  - copia config.js
// Uso: cd build && npm install && npm run build
const fs = require('fs'), path = require('path'), babel = require('@babel/core');
const root = path.join(__dirname, '..'), dist = path.join(root, 'dist');
const opts = { presets: [['@babel/preset-env', { targets: { chrome: '38' }, modules: false, loose: true }]], compact: true, comments: false, sourceType: 'script', babelrc: false, configFile: false };

fs.mkdirSync(dist, { recursive: true });
let html = fs.readFileSync(path.join(root, 'src', 'index.html'), 'utf8');

// scripts embutidos
let n = 0;
html = html.replace(/<script>([\s\S]*?)<\/script>/g, (m, code) => {
  n++;
  const out = babel.transformSync(code, opts).code;
  if (/\basync\b|\bawait\b|=>|\bclass\s|`/.test(out.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g, ''))) console.warn('aviso: sintaxe moderna restante no script', n);
  return '<script>' + out + '</script>';
});

// three.js convertido
const threeOut = path.join(dist, 'three.r128.es5.js');
const threeSrc = path.join(__dirname, 'three.r128.min.js');
if (!fs.existsSync(threeOut) || fs.statSync(threeOut).mtimeMs < fs.statSync(threeSrc).mtimeMs) {
  const t = babel.transformSync(fs.readFileSync(threeSrc, 'utf8'), Object.assign({}, opts, { compact: true }));
  fs.writeFileSync(threeOut, t.code);
}
html = html.replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js', 'three.r128.es5.js');

fs.writeFileSync(path.join(dist, 'index.html'), html);
// versão leve (cenas 360° pré-renderizadas): não precisa do three.js
const lite = html.replace('<script src="three.r128.es5.js"></script>', '');
if (lite === html) console.warn('aviso: tag do three.js não encontrada para leve.html');
fs.writeFileSync(path.join(dist, 'leve.html'), lite);
fs.writeFileSync(path.join(dist, 'realista.html'), lite); // fotos 360° reais (mesmo arquivo; o caminho decide)
fs.copyFileSync(path.join(root, 'config.js'), path.join(dist, 'config.js'));
// filme interativo (/filme): página própria, só vídeos
const filmeSrc = path.join(root, 'src', 'filme.html');
if (fs.existsSync(filmeSrc)) fs.writeFileSync(path.join(dist, 'filme.html'), fs.readFileSync(filmeSrc, 'utf8').replace(/<script>([\s\S]*?)<\/script>/g, (m, code) => '<script>' + babel.transformSync(code, opts).code + '</script>'));
fs.writeFileSync(path.join(dist, 'vercel.json'), JSON.stringify({ cleanUrls: true }, null, 2) + '\n');
// imagens 360°
['pano', 'pano-real', 'cena-real', 'filme'].forEach(dir => {
  const src = path.join(root, dir);
  if (!fs.existsSync(src)) return;
  fs.mkdirSync(path.join(dist, dir), { recursive: true });
  fs.readdirSync(src).forEach(f => fs.copyFileSync(path.join(src, f), path.join(dist, dir, f)));
});
console.log('ok:', n, 'scripts convertidos;', Math.round(fs.statSync(threeOut).size / 1024), 'KB de three.js');

// ---------------------------------------------------------------- sala do detetive (/detetive): página própria, scripts em src/detetive/*.js
if (fs.existsSync(path.join(root, 'src', 'detetive'))) {
  const dir = path.join(root, 'src', 'detetive');
  const js = fs.readdirSync(dir).filter(f => /\.js$/.test(f)).sort().map(f => fs.readFileSync(path.join(dir, f), 'utf8')).join('\n');
  const code = babel.transformSync('{\n' + js + '\n}', opts).code;
  if (/\basync\b|\bawait\b|=>|\bclass\s|`/.test(code.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g, ''))) console.warn('aviso: sintaxe moderna restante em detetive');
  let page = fs.readFileSync(path.join(root, 'src', 'detetive.html'), 'utf8');
  page = page.replace('/*JOGO*/', () => code);
  fs.writeFileSync(path.join(dist, 'detetive.html'), page);
  console.log('ok: detetive.html', Math.round(page.length / 1024), 'KB');
}
