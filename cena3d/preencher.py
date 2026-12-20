# Escape 42 · preenche as sobras dos atlas assados (cor_*.jpg e luz_*.jpg) com a cor das bordas das ilhas.
# Sem isso, o fundo preto entre as ilhas vaza para dentro dos móveis/paredes quando a TV reduz a textura
# (mipmap) ou pela compressão JPEG: aparecem pontilhados e manchas escuras nas bordas.
# Uso: blender -b -P preencher.py -- <pasta cena-real>
import bpy, sys, os, struct
import numpy as np

DIR = sys.argv[sys.argv.index('--') + 1]

def tris_lm(path):
    b = open(path, 'rb').read(); nv, ni = struct.unpack_from('<II', b, 0)
    v = np.frombuffer(b, dtype=np.uint8, count=nv * 24, offset=8).reshape(nv, 24)
    lm = np.frombuffer(v[:, 20:24].tobytes(), dtype='<u2').reshape(nv, 2).astype(np.float64) / 65535.
    idx = np.frombuffer(b, dtype='<u2', count=ni, offset=8 + nv * 24).reshape(-1, 3)
    return lm[idx]  # (ntri, 3, 2)

def raster(tris, res):
    m = np.zeros((res, res), bool)
    for t in tris * res:
        x0, y0 = np.floor(t.min(0)).astype(int) - 1; x1, y1 = np.ceil(t.max(0)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, res - 1), min(y1, res - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, ay), (bx, by), (cx, cy) = t
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12: continue
        w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
        w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
        e = 1.2 / max(abs(d), 1.0) ** .5  # um pouco de folga: pega os pixels que a borda corta
        inside = (w0 >= -e) & (w1 >= -e) & (1 - w0 - w1 >= -e)
        m[y0:y1 + 1, x0:x1 + 1] |= inside
    return m

def grow(m, n):
    for _ in range(n):
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; m = g
    return m

def pushpull(img, m):
    # pirâmide: média só dos pixels válidos; depois desce preenchendo os vazios
    levels = [(img * m[..., None], m.astype(np.float32))]
    while levels[-1][1].shape[0] > 1:
        c, w = levels[-1]; h = c.shape[0] // 2
        c2 = c[:h * 2, :h * 2].reshape(h, 2, h, 2, 3).sum((1, 3)); w2 = w[:h * 2, :h * 2].reshape(h, 2, h, 2).sum((1, 3))
        levels.append((c2, w2))
    fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[..., None]
    for c, w in reversed(levels[:-1]):
        up = np.repeat(np.repeat(fill, 2, 0), 2, 1)[:c.shape[0], :c.shape[1]]
        mean = c / np.maximum(w, 1e-6)[..., None]
        fill = np.where((w > 0)[..., None], mean, up)
    return np.where(m[..., None], img, fill)

def run(jpg, bins):
    p = os.path.join(DIR, jpg)
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'
    res = im.size[0]; a = np.empty(res * res * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(res, res, 4)[:, :, :3].copy()
    m = np.zeros((res, res), bool)
    for b in bins: m |= raster(tris_lm(os.path.join(DIR, b)), res)
    m = grow(m, 2)  # 2 pixels da margem que o Blender já assou (dado bom)
    out = pushpull(a, m)
    rgba = np.ones((res, res, 4), np.float32); rgba[:, :, :3] = np.clip(out, 0, 1)
    im2 = bpy.data.images.new(jpg + '_f', res, res, alpha=False); im2.colorspace_settings.name = 'Non-Color'
    im2.pixels.foreach_set(rgba.ravel()); im2.file_format = 'JPEG'; im2.save(filepath=p, quality=93)
    print('PREENCHIDO', jpg, res, 'ilhas %.0f%%' % (m.mean() * 100))

for f in sorted(os.listdir(DIR)):
    if f.endswith('.jpg') and (f.startswith('cor_') or f.startswith('luz_')):
        b = f[:-4] + '.bin'
        if os.path.exists(os.path.join(DIR, b)): run(f, [b])
