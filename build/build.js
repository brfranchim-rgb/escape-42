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
fs.copyFileSync(path.join(root, 'config.js'), path.join(dist, 'config.js'));
console.log('ok:', n, 'scripts convertidos;', Math.round(fs.statSync(threeOut).size / 1024), 'KB de three.js');
