# Escape 42 · Sala do detetive: gera as texturas (repetidas, decalques e o quadro de investigação).
# Uso: python texturas_detetive.py <pasta de saída do jogo> <pasta de texturas do Blender>
# Precisa de numpy e pillow. As fontes ficam em cena3d/fontes.
import os, sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', 'cena-detetive')
BTX = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'tex_det')
os.makedirs(OUT, exist_ok=True); os.makedirs(BTX, exist_ok=True)
FD = os.path.join(ROOT, 'fontes')
def F(name, size): return ImageFont.truetype(os.path.join(FD, name), size)
TYPE, HAND, MARK, HEAD, MONO = 'SpecialElite.ttf', 'Caveat.ttf', 'Marker.ttf', 'Oswald.ttf', 'CourierPrime.ttf'
rng = np.random.default_rng(42); R = random.Random(42)

def save(im, name, q=90, both=False):
    im = im.convert('RGB'); im.save(os.path.join(OUT, name), quality=q)
    if both: im.save(os.path.join(BTX, name.replace('.jpg', '.png')))

def fbm(h, w, oct=5, base=4, seed=0):
    """ruído fractal que se repete (tileable), 0..1"""
    g = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1.; tot = 0.
    for o in range(oct):
        n = base * 2 ** o
        small = g.random((n, n)).astype(np.float32)
        big = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC, reducing_gap=None), np.float32) / 255
        # bicúbico a partir de grade periódica: emenda suave repetindo a grade
        sm = np.tile(small, (3, 3)); bi = Image.fromarray((sm * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BICUBIC)
        big = np.array(bi, np.float32)[h:2 * h, w:2 * w] / 255
        acc += big * amp; tot += amp; amp *= .5
    return acc / tot

def tint(v, lo, hi):
    v = np.clip(v, 0, 1)[..., None]; return (np.array(lo) * (1 - v) + np.array(hi) * v)

def to_img(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ------------------------------------------------------------------ piso: tacos de madeira (espinha de peixe "cesta"), 1024 px = 0,84 m
def piso():
    S = 1024; a = np.zeros((S, S, 3), np.float32)
    n = 4; cell = S // n  # quadrado de 21 cm com 3 tacos de 7 cm, alternando direção
    grain = fbm(S, S, 4, 8, 3)
    for j in range(n):
        for i in range(n):
            horiz = (i + j) % 2 == 0
            for k in range(3):
                t = R.random()
                base = np.array([150, 98, 52]) * (0.82 + .3 * t)
                x0, y0 = i * cell, j * cell
                if horiz: ys, xs = slice(y0 + k * cell // 3, y0 + (k + 1) * cell // 3), slice(x0, x0 + cell)
                else: xs, ys = slice(x0 + k * cell // 3, x0 + (k + 1) * cell // 3), slice(y0, y0 + cell)
                h_, w_ = a[ys, xs].shape[:2]
                # veios ao longo do taco
                L = np.linspace(0, 1, w_ if horiz else h_)
                ph = R.random() * 10; fr = R.uniform(18, 34)
                stripes = .5 + .5 * np.sin(L * fr + ph + np.sin(L * 7 + ph) * 1.5)
                st = stripes[None, :] if horiz else stripes[:, None]
                g = grain[ys, xs]
                v = .78 + .14 * st + .2 * (g - .5)
                a[ys, xs] = base * v[..., None]
                # junta entre tacos
                if horiz: a[ys.start:ys.start + 2, xs] *= .55; a[ys, xs.start:xs.start + 2] *= .55
                else: a[ys, xs.start:xs.start + 2] *= .55; a[ys.start:ys.start + 2, xs] *= .55
    a = a * (0.97 + .06 * fbm(S, S, 3, 2, 9))[..., None]
    save(to_img(a), 'piso_taco.jpg')

# ------------------------------------------------------------------ parede pintada (massa corrida, creme claro), 1024 px = 2 m
def tinta():
    S = 1024; n = fbm(S, S, 6, 4, 1)
    save(to_img(tint(n * .5 + .25, (226, 217, 199), (236, 228, 212))), 'tinta_o.jpg')

# ------------------------------------------------------------------ tijolo aparente limpo, 1024 px = 0,96 m (tijolo 20 x 6 cm + junta 1 cm)
def tijolo():
    S = 1024; px = S / .96; bw, bh, j = .20 * px, .06 * px, .011 * px
    a = np.zeros((S, S, 3), np.float32); a[:] = (196, 186, 170)  # argamassa clara
    rows = int(round(S / (bh + j)))
    rh = S / rows; cols = int(round(S / (bw + j))); cw = S / cols
    tex = fbm(S, S, 5, 8, 5)
    for r in range(rows):
        off = (cw / 2) if r % 2 else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + off + j / 2; x1 = x0 + cw - j; y0 = r * rh + j / 2; y1 = y0 + rh - j
            t = R.random(); col = np.array([132, 70, 52]) * (0.8 + .3 * t) + np.array([12, 10, 8]) * R.random()
            for xa, xb in ((x0, x1), (x0 - S, x1 - S), (x0 + S, x1 + S)):
                xa_, xb_ = int(max(0, round(xa))), int(min(S, round(xb)))
                if xb_ <= xa_: continue
                ya, yb = int(round(y0)), int(round(y1))
                a[ya:yb, xa_:xb_] = col
    a *= (0.86 + .28 * tex)[..., None]
    a = np.array(to_img(a).filter(ImageFilter.GaussianBlur(.7)), np.float32)
    save(to_img(a), 'tijolo.jpg')

# ------------------------------------------------------------------ forro de placas minerais 62,5 cm
def forro():
    S = 512; n = fbm(S, S, 5, 16, 7)
    a = tint(n * .5 + .25, (222, 220, 212), (236, 235, 229))
    g = np.random.default_rng(3).random((S, S)) < .006  # furinhos
    a[g] *= .86
    a[:3, :] *= .7; a[:, :3] *= .7; a[-2:, :] *= .85; a[:, -2:] *= .85
    save(to_img(a), 'forro.jpg')

# ------------------------------------------------------------------ fotos P&B "reveladas" (desenhadas)
def grain_bw(im, amt=18, seed=0):
    a = np.array(im.convert('L'), np.float32)
    a += np.random.default_rng(seed).normal(0, amt, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')

def vignette(im, k=.55):
    w, h = im.size; y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    a = np.array(im, np.float32) * (1 - k * np.clip(d - .55, 0, 1) ** 1.5)[..., None]
    return to_img(a)

def photo_portrait(w, h, hair=40, bg=170, seed=1, woman=True, glasses=False, suit=False):
    im = Image.new('L', (w, h), bg); d = ImageDraw.Draw(im)
    for i in range(h): d.line([(0, i), (w, i)], fill=int(bg + 30 * (i / h - .5)))
    cx = w / 2; hy = h * .42; hr = w * .19
    # ombros
    if woman: d.rounded_rectangle([cx - hr * 1.3, hy - hr * 1.2, cx + hr * 1.3, hy + hr * 1.55], radius=int(hr * .9), fill=hair)  # cabelo longo (atrás)
    d.ellipse([cx - w * .48, h * .70, cx + w * .48, h * 1.35], fill=55 if suit else 90)
    if suit: d.polygon([(cx - w * .1, h * .72), (cx + w * .1, h * .72), (cx, h * .95)], fill=225); d.polygon([(cx - w * .03, h * .74), (cx + w * .03, h * .74), (cx + w * .02, h * .93), (cx - w * .02, h * .93)], fill=40)
    d.rectangle([cx - hr * .45, hy + hr * .6, cx + hr * .45, h * .76], fill=150)  # pescoço
    d.ellipse([cx - hr, hy - hr * 1.15, cx + hr, hy + hr * 1.05], fill=172)  # rosto
    if not woman: d.chord([cx - hr * 1.02, hy - hr * 1.28, cx + hr * 1.02, hy - hr * .1], 180, 360, fill=hair); d.ellipse([cx - hr * 1.08, hy - hr * .45, cx - hr * .9, hy + hr * .1], fill=hair); d.ellipse([cx + hr * .9, hy - hr * .45, cx + hr * 1.08, hy + hr * .1], fill=hair)
    else: d.chord([cx - hr * 1.08, hy - hr * 1.32, cx + hr * 1.08, hy + hr * .1], 180, 360, fill=hair); d.polygon([(cx - hr * .9, hy - hr * .6), (cx + hr * .2, hy - hr * .95), (cx + hr * .95, hy - hr * .5), (cx + hr * .9, hy - hr * 1.1), (cx - hr * .9, hy - hr * 1.1)], fill=hair)
    for s in (-1, 1):
        ex = cx + s * hr * .38; d.ellipse([ex - hr * .12, hy - hr * .12, ex + hr * .12, hy + hr * .02], fill=45)
        d.line([(ex - hr * .2, hy - hr * .32), (ex + hr * .2, hy - hr * .3)], fill=70, width=max(2, int(hr * .06)))
        if glasses: d.ellipse([ex - hr * .3, hy - hr * .28, ex + hr * .3, hy + hr * .18], outline=30, width=max(2, int(hr * .05)))
    d.line([(cx, hy - hr * .05), (cx - hr * .08, hy + hr * .35), (cx + hr * .05, hy + hr * .38)], fill=120, width=max(2, int(hr * .05)))
    d.arc([cx - hr * .35, hy + hr * .4, cx + hr * .35, hy + hr * .72], 20, 160, fill=90, width=max(2, int(hr * .06)))
    im = im.filter(ImageFilter.GaussianBlur(w / 260))
    return vignette(grain_bw(im, 12, seed))

def photo_car(w, h, plate='BZK-4471', seed=2):
    im = Image.new('L', (w, h), 150); d = ImageDraw.Draw(im)
    for i in range(h): d.line([(0, i), (w, i)], fill=int(200 - 60 * i / h))
    d.rectangle([0, h * .62, w, h], fill=105)  # rua
    d.rectangle([0, h * .58, w, h * .63], fill=160)  # calçada
    for k in range(5): d.rectangle([w * (.02 + k * .21), h * .1, w * (.17 + k * .21), h * .55], fill=120 + 10 * (k % 2))  # prédios
    for k in range(5):
        for yy in range(3): d.rectangle([w * (.04 + k * .21), h * (.15 + yy * .12), w * (.15 + k * .21), h * (.22 + yy * .12)], fill=80)
    # Opala visto de trás, 3/4
    bx0, bx1, by0, by1 = w * .16, w * .84, h * .48, h * .86
    d.rounded_rectangle([bx0, by0 + h * .06, bx1, by1], radius=int(h * .05), fill=28)
    d.polygon([(w * .27, by0 + h * .07), (w * .34, h * .36), (w * .66, h * .36), (w * .73, by0 + h * .07)], fill=34)
    d.polygon([(w * .31, by0 + h * .06), (w * .36, h * .39), (w * .64, h * .39), (w * .69, by0 + h * .06)], fill=110)  # vidro traseiro
    d.rectangle([bx0 + w * .02, by0 + h * .13, bx0 + w * .13, by0 + h * .18], fill=150); d.rectangle([bx1 - w * .13, by0 + h * .13, bx1 - w * .02, by0 + h * .18], fill=150)  # lanternas
    d.rectangle([bx0, by1 - h * .08, bx1, by1 - h * .04], fill=170)  # para-choque cromado
    for s in (bx0 + w * .04, bx1 - w * .14): d.rectangle([s, by1 - h * .02, s + w * .1, by1 + h * .04], fill=12)  # pneus
    pw, ph = w * .3, h * .09; px0 = w / 2 - pw / 2; py0 = by0 + h * .2
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=225, outline=20, width=2)
    fs = int(ph * .95)
    while d.textlength(plate, font=F(MONO, fs)) > pw * .92: fs -= 1
    f = F(MONO, fs); tw = d.textlength(plate, font=f)
    d.text((w / 2 - tw / 2, py0 - ph * .05), plate, fill=15, font=f)
    im = im.filter(ImageFilter.GaussianBlur(w / 900))
    return vignette(grain_bw(im, 14, seed))

def photo_viaduct(w, h, seed=3):
    im = Image.new('L', (w, h), 190); d = ImageDraw.Draw(im)
    for i in range(h): d.line([(0, i), (w, i)], fill=int(205 - 40 * i / h))
    for k in range(7): d.rectangle([w * k / 7, h * (.12 + .08 * (k % 3)), w * (k + .9) / 7, h * .6], fill=110 + 12 * (k % 3))
    d.rectangle([0, h * .52, w, h * .6], fill=70)  # tabuleiro
    for k in range(6): d.polygon([(w * (.05 + k * .18), h * .6), (w * (.14 + k * .18), h * .6), (w * (.12 + k * .18), h), (w * (.07 + k * .18), h)], fill=85)
    for k in range(20): d.line([(w * k / 20, h * .47), (w * k / 20, h * .52)], fill=50, width=2)
    d.line([(0, h * .47), (w, h * .47)], fill=50, width=3)
    for k in range(3): d.ellipse([w * (.4 + k * .07), h * .38, w * (.42 + k * .07), h * .41], fill=40); d.rectangle([w * (.4 + k * .07), h * .41, w * (.42 + k * .07), h * .5], fill=40)
    return vignette(grain_bw(im.filter(ImageFilter.GaussianBlur(w / 700)), 12, seed))

def photo_building(w, h, seed=4):
    im = Image.new('L', (w, h), 200); d = ImageDraw.Draw(im)
    d.rectangle([w * .1, h * .15, w * .9, h], fill=150)
    for yy in range(6):
        for xx in range(6): d.rectangle([w * (.15 + xx * .125), h * (.2 + yy * .12), w * (.23 + xx * .125), h * (.28 + yy * .12)], fill=70)
    d.rectangle([w * .1, h * .08, w * .9, h * .15], fill=60)
    f = F(HEAD, int(h * .055)); t = 'DIÁRIO PAULISTA'; tw = d.textlength(t, font=f); d.text((w / 2 - tw / 2, h * .085), t, fill=220, font=f)
    return vignette(grain_bw(im.filter(ImageFilter.GaussianBlur(w / 700)), 12, seed))

def polaroid(ph, caption, cw, chh, cap_font=None):
    """moldura branca de foto instantânea com legenda manuscrita"""
    w, h = ph.size; m = int(w * .06)
    im = Image.new('RGB', (w + 2 * m, h + m + chh), (240, 238, 230)); im.paste(ph, (m, m))
    d = ImageDraw.Draw(im); f = cap_font or F(HAND, int(chh * .36))
    lines = caption.split('\n'); y = h + m + chh * .08
    for ln in lines: d.text((m, y), ln, fill=(25, 30, 70), font=f); y += f.size * 1.02
    return im

def paper(w, h, col=(244, 240, 228), lines=False, seed=0):
    n = fbm(h, w, 4, 4, seed) if w * h < 4e6 else np.full((h, w), .5)
    a = tint(n, [c - 10 for c in col], col)
    im = to_img(a)
    if lines:
        d = ImageDraw.Draw(im)
        for y in range(int(h * .12), h, int(h * .055)): d.line([(0, y), (w, y)], fill=(170, 190, 215), width=2)
        d.line([(int(w * .1), 0), (int(w * .1), h)], fill=(215, 150, 150), width=2)
    return im

def text_block(d, xy, text, font, fill, width, spacing=1.15):
    x, y = xy
    for para in text.split('\n'):
        words = para.split(' '); line = ''
        for wd in words:
            t = (line + ' ' + wd).strip()
            if d.textlength(t, font=font) > width and line:
                d.text((x, y), line, fill=fill, font=font); y += font.size * spacing; line = wd
            else: line = t
        d.text((x, y), line, fill=fill, font=font); y += font.size * spacing
    return y

# ------------------------------------------------------------------ quadro de investigação: 2048 x 1024 = 2,4 x 1,2 m
def quadro():
    W, H = 2048, 1024
    n = fbm(H, W, 6, 16, 11); n2 = np.random.default_rng(5).random((H, W)).astype(np.float32)
    a = tint(n * .7 + n2 * .3, (150, 108, 66), (196, 152, 102))  # cortiça
    im = to_img(a).filter(ImageFilter.GaussianBlur(.6)); d = ImageDraw.Draw(im)
    items = []
    def place(img, x, y, ang, key, title, text):
        img = img.convert('RGBA'); r = img.rotate(ang, resample=Image.BICUBIC, expand=True)
        sh = Image.new('RGBA', r.size, (0, 0, 0, 0)); sa = np.array(r)[..., 3]
        shadow = Image.fromarray(np.dstack([np.zeros_like(sa)] * 3 + [(sa * .45).astype(np.uint8)])).filter(ImageFilter.GaussianBlur(6))
        im.paste(shadow, (int(x + 7), int(y + 9)), shadow); im.paste(r, (int(x), int(y)), r)
        rect = [x / W, y / H, (x + r.size[0]) / W, (y + r.size[1]) / H]
        items.append(dict(id=key, rect=[round(v, 4) for v in rect], title=title, text=text))
        return (x + r.size[0] / 2, y + 22)
    pins = {}
    # ficha do caso (título)
    c = paper(440, 250, (246, 244, 236), seed=1); cd = ImageDraw.Draw(c)
    cd.rectangle([0, 0, 440, 34], fill=(180, 40, 36)); cd.text((14, 2), 'POLÍCIA CIVIL · 42º D.P.', fill=(250, 245, 235), font=F(HEAD, 24))
    cd.text((16, 44), 'CASO Nº 0317', fill=(20, 20, 30), font=F(MARK, 54))
    cd.text((18, 118), 'Helena Duarte', fill=(20, 20, 30), font=F(TYPE, 34))
    cd.text((18, 160), 'desaparecida em 14/03/1994', fill=(40, 40, 50), font=F(TYPE, 26))
    cd.text((18, 200), 'responsável: Det. ____________', fill=(60, 60, 70), font=F(TYPE, 22))
    pins['caso'] = place(c, 800, 40, -1.5, 'caso', 'Ficha do caso', 'CASO Nº 0317 · Helena Duarte, desaparecida em 14/03/1994. Polícia Civil, 42º Distrito Policial.')
    # Helena
    p = polaroid(photo_portrait(300, 300, hair=38, seed=11), 'Helena Duarte, 31\njornalista · Diário Paulista', 300, 110)
    pins['helena'] = place(p, 300, 60, 3, 'helena', 'Foto: Helena Duarte', 'Helena Duarte, 31 anos, repórter de política do Diário Paulista. Investigava as obras do Viaduto do Chá.')
    # Opala
    p = polaroid(photo_car(420, 300), 'Opala preto rondando a redação\n12/03 · placa anotada', 420, 110)
    pins['carro'] = place(p, 1350, 70, -2.5, 'carro', 'Foto: Opala preto', 'Opala preto parado em frente à redação no dia 12/03. Placa: BZK-4471. Anotação: "rondando a redação, porteiro anotou a placa".')
    # vereador
    p = polaroid(photo_portrait(280, 280, hair=70, woman=False, glasses=True, suit=True, seed=13), 'Ver. Otávio Prado\ncomissão de obras', 280, 110)
    pins['prado'] = place(p, 1700, 500, 4, 'prado', 'Foto: vereador Otávio Prado', 'Vereador Otávio Prado, presidente da comissão de obras da Câmara. Escrito embaixo, à caneta: "P.?"')
    # recorte de jornal
    j = paper(460, 330, (232, 226, 210), seed=4); jd = ImageDraw.Draw(j)
    jd.text((16, 10), 'DIÁRIO PAULISTA · 02/03/1994', fill=(60, 60, 60), font=F(HEAD, 22)); jd.line([(16, 40), (444, 40)], fill=(60, 60, 60), width=2)
    y = text_block(jd, (16, 48), 'Obras do viaduto custam o triplo do previsto', F(HEAD, 40), (15, 15, 15), 428, 1.3)
    jd.text((16, y + 4), 'Por Helena Duarte', fill=(40, 40, 40), font=F(TYPE, 22))
    text_block(jd, (16, y + 36), 'Documentos obtidos pela reportagem mostram notas fiscais de uma mesma empreiteira aprovadas pela comissão de obras da Câmara...', F(TYPE, 19), (50, 50, 50), 428, 1.2)
    pins['jornal'] = place(j, 260, 540, -3, 'jornal', 'Recorte de jornal', 'Diário Paulista, 02/03/1994: "Obras do viaduto custam o triplo do previsto", por Helena Duarte. Notas de uma mesma empreiteira aprovadas pela comissão de obras da Câmara.')
    # mapa do centro
    m = paper(520, 380, (236, 234, 220), seed=6); md = ImageDraw.Draw(m)
    for k in range(9): md.line([(0, 30 + k * 42), (520, 10 + k * 46)], fill=(200, 196, 180), width=7)
    for k in range(8): md.line([(20 + k * 66, 0), (50 + k * 60, 380)], fill=(200, 196, 180), width=7)
    md.line([(60, 300), (470, 120)], fill=(170, 200, 220), width=26)  # vale do Anhangabaú
    md.line([(150, 120), (380, 300)], fill=(120, 120, 120), width=14)  # viaduto
    md.text((200, 160), 'VIADUTO DO CHÁ', fill=(40, 40, 40), font=F(HEAD, 22))
    md.text((14, 8), 'CENTRO · SÃO PAULO', fill=(60, 60, 60), font=F(HEAD, 22))
    md.ellipse([230, 175, 330, 255], outline=(200, 20, 20), width=6)
    md.text((330, 250), 'último sinal\ndo bip dela', fill=(200, 20, 20), font=F(HAND, 30))
    md.text((40, 320), 'Bar Estrela', fill=(30, 30, 90), font=F(HAND, 30)); md.ellipse([30, 300, 44, 314], fill=(30, 30, 90))
    pins['mapa'] = place(m, 760, 360, 1.5, 'mapa', 'Mapa do centro', 'Mapa do centro de São Paulo. Círculo vermelho no Viaduto do Chá: "último sinal do bip dela". Marcado também: Bar Estrela.')
    # bilhetes
    def note(txt, col, sz=210, fsz=38, seed=0):
        nt = paper(sz, sz, col, seed=seed); nd = ImageDraw.Draw(nt)
        text_block(nd, (14, 12), txt, F(HAND, fsz), (20, 25, 60), sz - 24, 1.0); return nt
    pins['n1'] = place(note('Quem é "P."?\nagenda dela!', (246, 226, 110), seed=7), 1440, 545, -6, 'n1', 'Bilhete amarelo', '"Quem é P.? Agenda dela!"')
    pins['n2'] = place(note('Corvo = informante\nsó fala por e-mail', (250, 200, 210), seed=8), 1830, 90, 5, 'n2', 'Bilhete rosa', '"Corvo = informante. Só fala por e-mail."')
    pins['n3'] = place(note('senha do PC =\nnº do caso', (180, 222, 236), 180, 34, seed=9), 60, 380, -4, 'n3', 'Bilhete azul', '"Senha do PC = número do caso."')
    # depoimento
    t = paper(360, 220, (248, 247, 242), seed=10); td = ImageDraw.Draw(t)
    td.text((14, 10), 'DEPOIMENTO', fill=(30, 30, 30), font=F(HEAD, 26))
    text_block(td, (14, 48), 'Sr. Jair, porteiro da redação: "Ela saiu sozinha às 22h50, com um envelope pardo. Disse que ia encontrar uma pessoa."', F(TYPE, 19), (40, 40, 40), 332)
    pins['depo'] = place(t, 1150, 760, 2, 'depo', 'Depoimento do porteiro', 'Sr. Jair, porteiro da redação: "Ela saiu sozinha às 22h50, com um envelope pardo. Disse que ia encontrar uma pessoa."')
    # comprovante do bar
    b = paper(190, 230, (250, 250, 246), seed=12); bd = ImageDraw.Draw(b)
    bd.text((14, 10), 'BAR ESTRELA', fill=(30, 30, 30), font=F(MONO, 24))
    for k, ln in enumerate(['14/03/94 22:15', '1 café ... 0,80', '1 água ... 0,60', '------------', 'TOTAL 1,40', 'obrigado!']): bd.text((14, 50 + k * 32), ln, fill=(50, 50, 50), font=F(MONO, 20))
    pins['bar'] = place(b, 590, 740, -8, 'bar', 'Comprovante do Bar Estrela', 'Bar Estrela, 14/03/94, 22:15. Um café e uma água. Achado na bolsa de Helena.')
    # alfinetes e barbante vermelho
    pin_xy = {k: v for k, v in pins.items()}
    links = [('helena', 'caso'), ('helena', 'jornal'), ('caso', 'carro'), ('carro', 'prado'), ('jornal', 'mapa'), ('mapa', 'prado'), ('helena', 'n3'), ('mapa', 'bar'), ('n1', 'prado'), ('depo', 'mapa')]
    sd = ImageDraw.Draw(im)
    for a_, b_ in links:
        (x0, y0), (x1, y1) = pin_xy[a_], pin_xy[b_]
        sd.line([(x0 + 3, y0 + 4), (x1 + 3, y1 + 4)], fill=(60, 30, 20), width=4)  # sombra do barbante
        sd.line([(x0, y0), (x1, y1)], fill=(196, 24, 28), width=4)
    for k, (x, y) in pin_xy.items():
        sd.ellipse([x - 9 + 3, y - 9 + 4, x + 9 + 3, y + 9 + 4], fill=(60, 40, 30))
        sd.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(210, 30, 30)); sd.ellipse([x - 4, y - 6, x + 1, y - 1], fill=(255, 150, 150))
    # moldura de madeira (8 cm desenhados na textura? não: a moldura é geometria). Só escurece a borda.
    save(im, 'quadro.jpg', 92, both=True)
    with open(os.path.join(OUT, 'quadro.json'), 'w', encoding='utf-8') as f: json.dump(items, f, ensure_ascii=False, separators=(',', ':'))

# ------------------------------------------------------------------ decalques da parede e da mesa
def mapa_parede():
    W, H = 1024, 768; im = paper(W, H, (232, 228, 206), seed=20); d = ImageDraw.Draw(im)
    for k in range(30): d.line([(R.random() * W, 0), (R.random() * W, H)], fill=(205, 198, 170), width=R.choice([5, 8, 12]))
    for k in range(24): d.line([(0, R.random() * H), (W, R.random() * H)], fill=(205, 198, 170), width=R.choice([5, 8, 12]))
    d.line([(0, 600), (300, 520), (700, 560), (1024, 470)], fill=(150, 185, 210), width=30)  # rio Tietê
    d.text((380, 500), 'RIO TIETÊ', fill=(80, 110, 140), font=F(HEAD, 30))
    d.rectangle([20, 20, 420, 92], fill=(245, 242, 230), outline=(60, 60, 60), width=3)
    d.text((34, 26), 'SÃO PAULO · 1994', fill=(30, 30, 30), font=F(HEAD, 46))
    for k in range(9): x, y = R.random() * W, R.random() * H; d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(200, 30, 30))
    im = im.resize((1024, 1024))
    save(im, 'mapa.jpg', 90)

def calendario():
    W, H = 512, 1024; im = paper(W, H, (250, 250, 247), seed=21); d = ImageDraw.Draw(im)
    ph = photo_viaduct(472, 360, 31).convert('RGB'); im.paste(ph, (20, 20))
    d.text((24, 392), 'MARÇO 1994', fill=(170, 30, 30), font=F(HEAD, 64))
    days = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S']
    for i, t in enumerate(days): d.text((30 + i * 66, 490), t, fill=(90, 90, 90), font=F(HEAD, 30))
    day = 1; col = 2
    for row in range(5):
        for c in range(7):
            if row == 0 and c < col: continue
            if day > 31: break
            x, y = 30 + c * 66, 540 + row * 82
            d.text((x, y), str(day), fill=(170, 30, 30) if c == 0 else (30, 30, 30), font=F(HEAD, 34))
            if day < 14: d.line([(x - 4, y + 40), (x + 44, y + 4)], fill=(30, 40, 120), width=3)
            if day == 14: d.ellipse([x - 12, y - 6, x + 56, y + 50], outline=(200, 20, 20), width=5)
            day += 1
    save(im, 'calendario.jpg', 90)

def relogio():
    S = 512; im = Image.new('RGB', (S, S), (248, 246, 240)); d = ImageDraw.Draw(im); c = S / 2
    for k in range(60):
        a = k * math.pi / 30; r0 = .40 * S if k % 5 else .36 * S
        d.line([(c + math.sin(a) * r0, c - math.cos(a) * r0), (c + math.sin(a) * .44 * S, c - math.cos(a) * .44 * S)], fill=(30, 30, 30), width=8 if k % 5 == 0 else 3)
    f = F(HEAD, 54)
    for h in range(1, 13):
        a = h * math.pi / 6; t = str(h); tw = d.textlength(t, font=f)
        d.text((c + math.sin(a) * .29 * S - tw / 2, c - math.cos(a) * .29 * S - 36), t, fill=(30, 30, 30), font=f)
    f2 = F(HEAD, 24); t = 'BRASIL'; d.text((c - d.textlength(t, font=f2) / 2, c + 60), t, fill=(140, 30, 30), font=f2)
    def hand(ang, ln, wd, col):
        d.line([(c - math.sin(ang) * 20, c + math.cos(ang) * 20), (c + math.sin(ang) * ln, c - math.cos(ang) * ln)], fill=col, width=wd)
    hand((3 + 20 / 60) * math.pi / 6, .25 * S, 14, (20, 20, 20)); hand(20 * math.pi / 30, .38 * S, 9, (20, 20, 20)); hand(41 * math.pi / 30, .40 * S, 3, (190, 30, 30))
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill=(20, 20, 20))
    save(im, 'relogio.jpg', 90)

def porta_vidro():
    # vidro jateado da porta, visto de dentro: o letreiro aparece espelhado
    W, H = 512, 512; n = fbm(H, W, 4, 8, 30); a = tint(n, (205, 210, 206), (226, 230, 226)); im = to_img(a); d = ImageDraw.Draw(im)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    f1, f2 = F(HEAD, 64), F(HEAD, 40)
    for t, f, y in (('INVESTIGAÇÕES', f1, 140), ('42º DISTRITO POLICIAL', f2, 230), ('DET. PLANTONISTA', f2, 290)):
        tw = ld.textlength(t, font=f); ld.text((W / 2 - tw / 2, y), t, fill=(70, 62, 40, 255), font=f)
    lay = ImageOps.mirror(lay); im.paste(lay, (0, 0), lay)
    save(im, 'porta_vidro.jpg', 90)

def docs_mesa():
    # capa da pasta do caso (vista de cima, na mesa)
    W, H = 512, 512; im = paper(W, H, (214, 180, 120), seed=40); d = ImageDraw.Draw(im)
    d.rectangle([60, 60, 452, 190], fill=(242, 238, 225), outline=(90, 70, 40), width=3)
    d.text((80, 70), 'CASO 0317', fill=(30, 30, 30), font=F(MARK, 56)); d.text((80, 140), 'Helena Duarte', fill=(40, 40, 40), font=F(TYPE, 34))
    d.text((70, 380), 'CONFIDENCIAL', fill=(180, 30, 30), font=F(HEAD, 64))
    d.rectangle([60, 372, 440, 462], outline=(180, 30, 30), width=5)
    save(im, 'pasta_caso.jpg', 90)
    # agenda de couro vermelha escura com etiqueta
    im = Image.new('RGB', (512, 512), (110, 30, 28)); n = fbm(512, 512, 5, 16, 41); a = np.array(im, np.float32) * (.85 + .25 * n[..., None]); im = to_img(a); d = ImageDraw.Draw(im)
    d.rectangle([150, 120, 362, 220], fill=(236, 228, 205)); d.text((176, 140), 'AGENDA 1994', fill=(60, 40, 30), font=F(HEAD, 36)); d.text((190, 180), 'H. Duarte', fill=(30, 30, 90), font=F(HAND, 32))
    save(im, 'agenda.jpg', 90)
    # jornal dobrado
    im = paper(512, 512, (226, 222, 208), seed=42); d = ImageDraw.Draw(im)
    d.text((20, 10), 'DIÁRIO PAULISTA', fill=(20, 20, 20), font=F(HEAD, 62)); d.line([(20, 92), (492, 92)], fill=(20, 20, 20), width=3)
    d.text((20, 96), 'São Paulo, quarta-feira, 16 de março de 1994', fill=(40, 40, 40), font=F(TYPE, 18))
    y = text_block(d, (20, 126), 'Repórter do Diário está desaparecida há dois dias', F(HEAD, 40), (15, 15, 15), 470, 1.05)
    ph = photo_portrait(200, 200, hair=38, seed=11).convert('RGB'); im.paste(ph, (20, int(y) + 10))
    for k in range(12): d.line([(240, y + 14 + k * 17), (492, y + 14 + k * 17)], fill=(140, 140, 140), width=6)
    for k in range(6): d.line([(20, y + 230 + k * 17), (492, y + 230 + k * 17)], fill=(140, 140, 140), width=6)
    save(im, 'jornal.jpg', 90)
    # bloco de recados ao lado do telefone (com o ramal do delegado)
    im = paper(256, 256, (250, 246, 200), seed=43); d = ImageDraw.Draw(im)
    text_block(d, (14, 10), 'Ramos (delegado)\n555-0142\nredação: ver lista', F(HAND, 36), (20, 30, 90), 230, 1.0)
    save(im, 'bloco.jpg', 90)

def lombadas():
    """atlas de lombadas de livros e pastas (para o Blender; vira cor assada)"""
    W, H = 1024, 1024; im = Image.new('RGB', (W, H), (60, 50, 40)); d = ImageDraw.Draw(im)
    cols = [(120, 30, 30), (30, 60, 110), (40, 90, 60), (160, 130, 70), (90, 60, 40), (40, 40, 45), (150, 140, 120), (100, 80, 120), (170, 90, 40), (210, 200, 180)]
    x = 0; row = 0
    while row < 4:
        w_ = R.randint(18, 46); c = R.choice(cols); y0 = row * 256
        d.rectangle([x, y0, x + w_, y0 + 255], fill=c)
        for k in range(R.randint(1, 3)): yy = y0 + R.randint(20, 230); d.rectangle([x + 2, yy, x + w_ - 2, yy + R.randint(3, 8)], fill=(220, 190, 110) if R.random() < .6 else (235, 230, 220))
        d.line([(x, y0), (x, y0 + 255)], fill=(20, 18, 15), width=2)
        x += w_
        if x > W: x = 0; row += 1
    im = im.filter(ImageFilter.GaussianBlur(.6))
    im.save(os.path.join(BTX, 'lombadas.png'))
    # pastas de arquivo (lombadas com etiqueta)
    im = Image.new('RGB', (512, 256), (40, 40, 40)); d = ImageDraw.Draw(im)
    for k in range(8):
        c = [(30, 50, 100), (110, 30, 30), (40, 80, 50), (40, 40, 40)][k % 4]
        d.rectangle([k * 64, 0, k * 64 + 62, 255], fill=c); d.rectangle([k * 64 + 10, 40, k * 64 + 52, 120], fill=(236, 230, 210)); d.ellipse([k * 64 + 22, 180, k * 64 + 40, 198], fill=(20, 20, 20))
        d.text((k * 64 + 14, 60), str(88 + k % 7), fill=(30, 30, 30), font=F(HAND, 34))
    im.save(os.path.join(BTX, 'pastas.png'))
    # teclas do telefone e do teclado do PC, painel da secretária
    im = Image.new('RGB', (256, 256), (25, 25, 25)); d = ImageDraw.Draw(im)
    for k, t in enumerate(['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']):
        x, y = 16 + (k % 3) * 80, 16 + (k // 3) * 60
        d.rounded_rectangle([x, y, x + 64, y + 48], 8, fill=(215, 212, 205)); d.text((x + 22, y + 4), t, fill=(20, 20, 20), font=F(HEAD, 32))
    im.save(os.path.join(BTX, 'teclas_tel.png'))
    im = Image.new('RGB', (512, 192), (200, 195, 180)); d = ImageDraw.Draw(im)
    for r in range(5):
        for k in range(15): d.rounded_rectangle([6 + k * 33.5, 8 + r * 36, 36 + k * 33.5, 40 + r * 36], 4, fill=(226, 222, 208), outline=(150, 145, 130))
    im.save(os.path.join(BTX, 'teclado_pc.png'))

def tapete():
    # tapete persa simplificado (vinho, bege e azul), 1024 px = 2,5 m
    S = 1024; im = Image.new('RGB', (S, S), (120, 34, 30)); d = ImageDraw.Draw(im)
    for k, (m_, c) in enumerate(((0, (196, 168, 112)), (22, (40, 52, 90)), (52, (120, 34, 30)), (70, (196, 168, 112)), (78, (120, 34, 30)))):
        d.rectangle([m_, m_, S - m_, S - m_], fill=c)
    for i in range(0, S, 38):  # barra decorada
        d.ellipse([i + 8, 30, i + 30, 46], fill=(196, 168, 112)); d.ellipse([i + 8, S - 46, i + 30, S - 30], fill=(196, 168, 112))
        d.ellipse([30, i + 8, 46, i + 30], fill=(196, 168, 112)); d.ellipse([S - 46, i + 8, S - 30, i + 30], fill=(196, 168, 112))
    c = S / 2
    for r, col in ((300, (40, 52, 90)), (260, (196, 168, 112)), (220, (140, 46, 38)), (150, (40, 52, 90)), (90, (196, 168, 112)), (40, (120, 34, 30))):
        d.polygon([(c, c - r), (c + r * 1.2, c), (c, c + r), (c - r * 1.2, c)], fill=col)
    for (x, y) in ((180, 180), (S - 180, 180), (180, S - 180), (S - 180, S - 180)):
        for r, col in ((80, (40, 52, 90)), (50, (196, 168, 112)), (22, (140, 46, 38))): d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=col)
    a = np.array(im, np.float32) * (.88 + .2 * fbm(S, S, 5, 32, 50))[..., None]
    n = np.random.default_rng(9).random((S, S)).astype(np.float32); a *= (.94 + .1 * n)[..., None]
    save(to_img(a).filter(ImageFilter.GaussianBlur(.8)), 'tapete.jpg', 90)

def cidade():
    # vista da janela: céu claro de tarde e prédios do centro, esmaecidos pela distância
    W, H = 1024, 512; y = np.linspace(0, 1, H)[:, None, None]
    a = (np.array([150, 190, 230]) * (1 - y) + np.array([232, 236, 238]) * y) * np.ones((1, W, 1))
    im = to_img(a); d = ImageDraw.Draw(im)
    for layer, (col, hmin, hmax) in enumerate((((196, 204, 212), 180, 330), ((168, 176, 186), 120, 280), ((140, 148, 158), 60, 220))):
        x = -20
        while x < W:
            w = R.randint(50, 130); h = R.randint(hmin, hmax); top = H - h
            d.rectangle([x, top, x + w, H], fill=col)
            for wy in range(top + 12, H - 10, 22):
                for wx in range(x + 8, x + w - 10, 16): d.rectangle([wx, wy, wx + 7, wy + 10], fill=tuple(c + 18 for c in col) if R.random() < .7 else tuple(c - 25 for c in col))
            x += w + R.randint(0, 12)
    save(im.filter(ImageFilter.GaussianBlur(1.2)).resize((1024, 1024)), 'cidade.jpg', 90, both=False)
    im.save(os.path.join(BTX, 'cidade.png'))

if __name__ == '__main__':
    piso(); tinta(); tijolo(); forro(); quadro(); mapa_parede(); calendario(); relogio(); porta_vidro(); docs_mesa(); lombadas(); tapete(); cidade()
    print('texturas ok ->', OUT)
