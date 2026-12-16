# Converte os renders (render/<nó>.png) nas fotos do jogo: pano-real/<nó>-{d,l}-{4k,2k}.jpg
# d = sem lanterna (penumbra fria), l = com a lanterna (cor cheia). Mesma ideia do build/realbake.html.
# uso: blender -b -P gerar_panos.py -- <pasta_render> <pasta_saida>
import bpy, sys, os
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
SRC, DST = a[0], a[1]
os.makedirs(DST, exist_ok=True)
sc = bpy.context.scene
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 82
sc.view_settings.view_transform = 'Standard'; sc.display_settings.display_device = 'sRGB'
rng = np.random.default_rng(7)

def save(arr, w, h, path):
    im = bpy.data.images.new('tmp', w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB'
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = arr
    im.pixels.foreach_set(rgba.ravel())
    if w > 2048:
        im.filepath_raw = path.replace('{r}', '4k'); im.file_format = 'JPEG'; im.save(quality=82)
        im.scale(2048, 1024)
    im.filepath_raw = path.replace('{r}', '2k'); im.file_format = 'JPEG'; im.save(quality=85)
    bpy.data.images.remove(im)

for f in sorted(os.listdir(SRC)):
    if not f.endswith('.png'): continue
    n = f[:-4]
    src = bpy.data.images.load(os.path.join(SRC, f))
    w, h = src.size
    px = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[..., :3]  # já em sRGB (0..1), com a linha de baixo primeiro
    l = .3 * px[..., 0:1] + .59 * px[..., 1:2] + .11 * px[..., 2:3]
    base = l + (px - l) * .85
    lit = np.power(np.clip(base, 0, 1), 1.04) * np.array([1.03, 1.0, .96], np.float32)
    dark = np.power(np.clip(l + (px - l) * .55, 0, 1), 1.1) * .5 * np.array([.88, .97, 1.05], np.float32)
    lit = np.clip(lit + (rng.random((h, w, 1), np.float32) - .5) * .02, 0, 1)
    dark = np.clip(dark + (rng.random((h, w, 1), np.float32) - .5) * .015, 0, 1)
    save(lit, w, h, os.path.join(DST, n + '-l-{r}.jpg'))
    save(dark, w, h, os.path.join(DST, n + '-d-{r}.jpg'))
    bpy.data.images.remove(src)
    print('PANO OK', n)
