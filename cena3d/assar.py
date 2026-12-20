# Escape 42 · "assa" a luz da cena 3D (hospital.py) para o jogo andar livre em tempo real na TV.
# Paredes, piso, forro e placas: textura que se repete (nítida de perto) x mapa de luz assado.
# Móveis e portas: cor final assada (luz + material) num atlas por sala.
# uso: blender -b -P assar.py -- <saida> [luz=1024] [moveis=2048] [amostras=256] [salas=p,s,k,d]
import bpy, bmesh, sys, os, math, json, struct, random
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(ROOT, '..', 'cena-real')
LM_RES = int(argv[1]) if len(argv) > 1 else 1024
PR_RES = int(argv[2]) if len(argv) > 2 else 2048
SAMPLES = int(argv[3]) if len(argv) > 3 else 256
ONLY = argv[4].split(',') if len(argv) > 4 else ['p', 's', 'k', 'd']
NOBAKE = '--nobake' in argv
os.makedirs(OUT, exist_ok=True)
RANGE, GAMMA = 6.0, 2.4  # codificação da luz em 8 bits: v = (x / RANGE) ^ (1 / GAMMA)

# ---------------------------------------------------------------- monta a cena (sem renderizar nada)
HOSP = os.path.join(ROOT, 'hospital.py')
sys.argv = [sys.argv[0], '--', os.path.join(ROOT, 'render_tmp'), '64', '1', '__nenhum__']
HG = {'__name__': '__main__', '__file__': HOSP}
exec(compile(open(HOSP, encoding='utf-8').read(), HOSP, 'exec'), HG)
sc = bpy.context.scene
S, P, K, OBST, H_S, H_P, H_K = HG['S'], HG['P'], HG['K'], HG['OBST'], HG['H_S'], HG['H_P'], HG['H_K']
ROOMS = {'p': dict(P, h=H_P, split=1.4, pre='pre'), 's': dict(S, h=H_S, split=1.4, pre='cir'), 'k': dict(K, h=H_K, split=1.2, pre='cor')}
DOORS = {'d1': dict(x=0, y=-3.1, w=.96, h=2.12, rooms='ps'), 'd2': dict(x=0, y=3.3, w=1.64, h=2.22, rooms='sk')}
dg = bpy.context.evaluated_depsgraph_get()

# ---------------------------------------------------------------- aplica modificadores e transformações (tudo em coordenadas do mundo)
for ob in list(sc.objects):
    if ob.type == 'MESH' and ob.hide_render: bpy.data.objects.remove(ob)  # recortes das portas/visores
dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in sc.objects if o.type == 'MESH']
for ob in meshes:
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(ob.matrix_world)
    ob.modifiers.clear(); mw = ob.matrix_world.copy()
    ob.parent = None; ob.matrix_world = mw  # mantém e depois zera
    ob.data = me; ob.matrix_world = Matrix.Identity(4)
for ob in list(sc.objects):
    if ob.type == 'EMPTY': bpy.data.objects.remove(ob)

# ---------------------------------------------------------------- materiais: sem metal (reflexo depende de onde se olha), sem brilho especular assado
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type != 'BSDF_PRINCIPLED': continue
        met = n.inputs['Metallic']
        was = (met.default_value > .5) or met.is_linked
        for l in list(met.links): m.node_tree.links.remove(l)
        met.default_value = 0.
        if was and not n.inputs['Base Color'].is_linked:
            c = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (c[0] * .62, c[1] * .62, c[2] * .62, 1)
            n.inputs['Roughness'].default_value = max(.45, n.inputs['Roughness'].default_value)
        if m.name not in ('vidro',) and n.inputs['Transmission Weight'].default_value > 0: n.inputs['Transmission Weight'].default_value = 0.

# ---------------------------------------------------------------- classifica os objetos
def center(ob):
    vs = ob.data.vertices
    if not len(vs): return Vector((0, 0, 0))
    a = Vector((0, 0, 0))
    for v in vs: a += v.co
    return a / len(vs)

def room_of(c, pad=.35):
    for r, R in ROOMS.items():
        if R['x0'] - pad < c.x < R['x1'] + pad and R['y0'] - pad < c.y < R['y1'] + pad: return r
    return None

DECAL_MATS = {'sign_cc', 'sign_saida', 'sign_preparo', 'sign_sala1', 'sign_raiox', 'sign_uti', 'sign_escada', 'sign_silencio', 'keypad', 'paper'}
SHELL_SUFFIX = ('_piso', '_forro', '_pS', '_pN', '_pW', '_pE')
groups = {}  # chave -> lista de objetos; chaves: 'shell_p', 'props_p', 'glass_p', 'props_d1'...
def add(k, ob): groups.setdefault(k, []).append(ob)
for ob in [o for o in sc.objects if o.type == 'MESH']:
    mats = [s.material.name for s in ob.material_slots if s.material]
    c = center(ob)
    if any(ob.name.startswith(R['pre'] + suf) for R in ROOMS.values() for suf in SHELL_SUFFIX):
        r = [k for k, R in ROOMS.items() if ob.name.startswith(R['pre'])][0]; add('shell_' + r, ob); continue
    door = None
    xs = [v.co.x for v in ob.data.vertices] or [0]
    for dk, D in DOORS.items():
        if abs(c.y - D['y']) < .2 and abs(c.x - D['x']) < D['w'] / 2 + .2 and c.z < D['h'] + .1 and max(xs) - min(xs) < D['w'] + .4: door = dk
    if ob.name.startswith('soleira1'): door = 'd1'
    if ob.name.startswith('soleira2'): door = 'd2'
    r = door or room_of(c)
    if r is None: print('SEM SALA', ob.name, tuple(c)); continue
    if mats and all(m == 'vidro' for m in mats): add('glass_' + r, ob); continue
    if mats and all(m in DECAL_MATS for m in mats) and r in ROOMS: add('shell_' + r, ob); continue
    add('props_' + r, ob)
print('GRUPOS', {k: len(v) for k, v in groups.items()})
# modelos importados muito detalhados: simplifica (a TV agradece; a luz assada esconde a diferença)
for k, obs in groups.items():
    if not k.startswith('props_'): continue
    for o in obs:
        n = len(o.data.polygons)
        if n > 2500:
            bpy.context.view_layer.objects.active = o
            d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = 2500 / n
            bpy.ops.object.modifier_apply(modifier='dec'); print('SIMPLIFICADO', o.name, n, '->', len(o.data.polygons))

def join(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    return ob

def inside(R, c, e=.012):
    return R['x0'] - e < c.x < R['x1'] + e and R['y0'] - e < c.y < R['y1'] + e and -e < c.z < R['h'] + e

def in_hole(c):
    for D in DOORS.values():
        if abs(c.x - D['x']) < D['w'] / 2 + .02 and abs(c.y - D['y']) < .2 and c.z < D['h'] + .02: return True
    return False

# ---------------------------------------------------------------- casca de cada sala: corta o lado de fora e separa azulejo / tinta
obj = {}
for r, R in ROOMS.items():
    ob = join('casca_' + r, groups['shell_' + r])
    bm = bmesh.new(); bm.from_mesh(ob.data)
    # divide as paredes na altura do azulejo
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, R['split']), plane_no=(0, 0, 1))
    dead = [f for f in bm.faces if not inside(R, f.calc_center_median()) and not in_hole(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(ob.data); bm.free()
    obj['shell_' + r] = ob
for k in list(groups):
    if k.startswith('shell_'): continue
    obj[k] = join(k.replace('props_', 'moveis_').replace('glass_', 'vidro_'), groups[k])

# faces dos móveis encostadas na parede/piso (de costas para a sala) ficam no mesmo plano da parede:
# ninguém as vê, e na TV (profundidade de 16 bits) elas "brigam" com a parede e piscam. Remove.
def hidden_faces(ob, R):
    bm = bmesh.new(); bm.from_mesh(ob.data); dead = []
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        if (abs(c.x - R['x0']) < .004 and n.x < -.9) or (abs(c.x - R['x1']) < .004 and n.x > .9) or \
           (abs(c.y - R['y0']) < .004 and n.y < -.9) or (abs(c.y - R['y1']) < .004 and n.y > .9) or \
           (abs(c.z) < .004 and n.z < -.9):
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(ob.data); bm.free()
    print('ESCONDIDAS', ob.name, len(dead))
for r, R in ROOMS.items():
    if 'props_' + r in obj: hidden_faces(obj['props_' + r], R)

# ---------------------------------------------------------------- material lógico de cada face da casca (o jogo desenha com textura que se repete)
def shell_mat(r, ob, f, c):
    m = ob.material_slots[f.material_index].material.name if ob.material_slots else ''
    if m in DECAL_MATS: return m
    if m.startswith('piso_'): return m
    if m == 'forro': return 'forro'
    if m.startswith('parede_'): return ('azulejo_' if c.z < ROOMS[r]['split'] - .001 else 'tinta_') + r
    return m

# ---------------------------------------------------------------- UV do mapa de luz
def lm_uv(ob, margin):
    me = ob.data
    lm = me.uv_layers.get('lm') or me.uv_layers.new(name='lm')
    if me.uv_layers.get('UVMap'): me.uv_layers['UVMap'].active_render = True
    else: lm.active_render = True
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0., correct_aspect=True, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- assar
sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False
def bake(ob, name, res, kind):
    img = bpy.data.images.new(name, res, res, float_buffer=True, alpha=False)
    for s in ob.material_slots:
        m = s.material
        if not m or not m.use_nodes: continue
        nt = m.node_tree; n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = img
        for o in nt.nodes: o.select = False
        n.select = True; nt.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if kind == 'luz': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True)
    else: bpy.ops.object.bake(type='COMBINED', pass_filter={'EMIT', 'DIRECT', 'INDIRECT', 'DIFFUSE', 'TRANSMISSION'}, use_clear=True)
    a = np.empty(res * res * 4, dtype=np.float32); img.pixels.foreach_get(a); a = a.reshape(res, res, 4)[:, :, :3]
    return a

def denoise(a):  # suaviza o ruído do Cycles sem borrar arestas fortes (média ponderada pela diferença de cor)
    out = a.copy(); acc = np.ones(a.shape[:2] + (1,), np.float32); s = out.copy()
    lum = a.mean(axis=2, keepdims=True) + .02
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            if not dx and not dy: continue
            b = np.roll(np.roll(a, dy, 0), dx, 1); bl = b.mean(axis=2, keepdims=True) + .02
            w = np.exp(-((np.log(bl / lum)) ** 2) / (2 * .25 ** 2)) * math.exp(-(dx * dx + dy * dy) / 4.5)
            s += b * w; acc += w
    return s / acc

def save(a, path):
    res = a.shape[0]
    v = np.clip(a / RANGE, 0, 1) ** (1 / GAMMA)
    rgba = np.ones((res, res, 4), np.float32); rgba[:, :, :3] = v
    img = bpy.data.images.new(os.path.basename(path), res, res, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = 'JPEG'; img.save(filepath=path, quality=92)

# ---------------------------------------------------------------- exporta malha (posição, uv da textura, uv do mapa de luz) por material
def export(ob, path, kind, r):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    lm = bm.loops.layers.uv.get('lm'); uvm = bm.loops.layers.uv.get('UVMap')
    by = {}
    for f in bm.faces:
        c = f.calc_center_median()
        key = shell_mat(r, ob, f, c) if kind == 'shell' else 'atlas'
        by.setdefault(key, []).append(f)
    verts = []; vidx = {}; draws = []; idx = []
    def uv_of(key, l, n):
        co = l.vert.co
        if key in DECAL_MATS: u = l[uvm].uv; return (u.x, u.y)
        if key.startswith('piso_'): s = 2.4 if key == 'piso_cirurgia' else 2.0; return (co.x / s, co.y / s)
        if key == 'forro': return (co.x / .625, co.y / .625)
        if key.startswith('azulejo_'): return ((co.x + co.y) / .6, co.z / .6)
        if key.startswith('tinta_'): return ((co.x if abs(n.y) > abs(n.x) else co.y) / 2.0, co.z / 2.0)
        return (0., 0.)
    for key, fs in by.items():
        start = len(idx)
        for f in fs:
            for l in f.loops:
                co = l.vert.co; a = uv_of(key, l, f.normal); b = l[lm].uv if lm else (0, 0)
                k = (round(co.x, 4), round(co.y, 4), round(co.z, 4), round(a[0], 4), round(a[1], 4), round(b[0], 5), round(b[1], 5))
                i = vidx.get(k)
                if i is None: i = vidx[k] = len(verts); verts.append(k)
                idx.append(i)
        draws.append([key, start, len(idx) - start])
    bm.free()
    if len(verts) > 65535: print('MUITOS VÉRTICES', path, len(verts))
    with open(path, 'wb') as fp:
        fp.write(struct.pack('<II', len(verts), len(idx)))
        for (x, y, z, u, v, s, t) in verts:
            fp.write(struct.pack('<5f2H', x, y, z, u, v, int(max(0, min(1, s)) * 65535 + .5), int(max(0, min(1, t)) * 65535 + .5)))
        fp.write(struct.pack('<%dH' % len(idx), *idx))
    print('MALHA', path, len(verts), 'vértices', len(idx) // 3, 'triângulos')
    return draws

manifest = {'range': RANGE, 'gamma': GAMMA, 'rooms': {}, 'doors': {}, 'eye': HG['EYE']}
for k, ob in obj.items():
    kind, r = k.split('_')
    if r not in ONLY and r[0] != 'd': continue
    if r[0] == 'd' and 'd' not in ONLY: continue
    if kind == 'glass':
        export(ob, os.path.join(OUT, 'vidro_%s.bin' % r), 'glass', r)
        (manifest['rooms'] if r in ROOMS else manifest['doors']).setdefault(r, {})['vidro'] = 'vidro_%s.bin' % r; continue
    res = LM_RES if kind == 'shell' else (PR_RES if r in ROOMS else PR_RES // 2)
    lm_uv(ob, .004 if kind == 'shell' else .003)
    name = ('luz_%s' if kind == 'shell' else 'cor_%s') % r
    if not NOBAKE:
        a = bake(ob, name, res, 'luz' if kind == 'shell' else 'cor')
        save(denoise(a), os.path.join(OUT, name + '.jpg'))
    draws = export(ob, os.path.join(OUT, name + '.bin'), kind, r)
    ent = {'mesh': name + '.bin', 'tex': name + '.jpg', 'draws': draws}
    if r in ROOMS: manifest['rooms'].setdefault(r, {})['casca' if kind == 'shell' else 'moveis'] = ent
    else: manifest['doors'].setdefault(r, {}).update(dict(ent, rooms=DOORS[r]['rooms']))
    print('ASSADO', name)

# ---------------------------------------------------------------- texturas que se repetem (azulejo, tinta, piso, forro, placas)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - .055)
def lin(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def load(name, size):
    im = bpy.data.images.load(os.path.join(ROOT, 'tex', name)); im.scale(size, size)
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(size, size, 4)[:, :, :3]
def write(a, name):  # a em linear
    res = a.shape[0]; rgba = np.ones((res, res, 4), np.float32); rgba[:, :, :3] = srgb(a)
    img = bpy.data.images.new(name, res, res); img.colorspace_settings.name = 'Non-Color'; img.pixels.foreach_set(rgba.ravel()); img.file_format = 'JPEG'
    img.save(filepath=os.path.join(OUT, name), quality=90)
def ramp(lum, lo, hi, p0=0., p1=1.):
    t = np.clip((lum - p0) / (p1 - p0), 0, 1)[:, :, None]; return np.array(lo) * (1 - t) + np.array(hi) * t
def bw(a): return a[:, :, 0] * .2126 + a[:, :, 1] * .7152 + a[:, :, 2] * .0722
def tiles(n, px, cols, mortar, mw, rng):  # n x n peças numa textura px, cor sorteada entre cols[0] e cols[1]
    a = np.zeros((px, px, 3), np.float32); cell = px / n
    for j in range(n):
        for i in range(n):
            t = rng.random(); a[int(j * cell):int((j + 1) * cell), int(i * cell):int((i + 1) * cell)] = np.array(cols[0]) * (1 - t) + np.array(cols[1]) * t
    y = np.arange(px)[:, None] % cell; x = np.arange(px)[None, :] % cell
    d = np.minimum(np.minimum(x, cell - x), np.minimum(y, cell - y))
    m = np.clip((mw - d) / 1.2 + .5, 0, 1)[:, :, None]
    return a * (1 - m) + np.array(mortar) * m
rng = random.Random(7)
if 'tex' in ONLY or True:
    TEXS = {}
    for r, tc, pc, nm in (('s', (.48, .64, .56), (.8, .83, .77), 's'), ('p', (.78, .82, .82), (.86, .87, .82), 'p'), ('k', (.55, .66, .6), (.8, .79, .7), 'k')):
        write(tiles(4, 512, (tc, [c * .96 for c in tc]), (.62, .62, .6), 512 / .6 * .002, rng), 'azulejo_%s.jpg' % r)
        pl = bw(load('plaster_grey_04_diff.jpg', 1024)); pl = lin(pl)
        write(ramp(pl, [c * .9 for c in pc], pc, .25, .75), 'tinta_%s.jpg' % r)
    g = lin(bw(load('granite_tile_03_diff.jpg', 2048))); write(ramp(g, (.22, .27, .25), (.45, .5, .47)), 'piso_cirurgia.jpg')
    g = lin(bw(load('interior_tiles_diff.jpg', 2048))); write(ramp(g, (.3, .28, .24), (.58, .54, .46)), 'piso_corredor.jpg')
    write(tiles(1, 256, ((.82, .82, .79), (.8, .8, .77)), (.6, .6, .58), 256 / .625 * .006, rng), 'forro.jpg')
    for k, f in (('sign_cc', 'sign_cc.png'), ('sign_saida', 'sign_saida.png'), ('sign_preparo', 'sign_preparo.png'), ('sign_sala1', 'sign_sala1.png'),
                 ('sign_raiox', 'sign_raiox.png'), ('sign_uti', 'sign_uti.png'), ('sign_escada', 'sign_escada.png'), ('sign_silencio', 'sign_silencio.png'),
                 ('keypad', 'keypad.png'), ('paper', 'clip_paper.png')):
        im = bpy.data.images.load(os.path.join(ROOT, 'tex', f)); w, h = im.size
        s = 1 << int(math.ceil(math.log2(max(w, h)))); im.scale(s, s)
        a = np.empty(s * s * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(s, s, 4)[:, :, :3]
        write(lin(a) if im.colorspace_settings.name != 'Non-Color' else a, k + '.jpg')
    manifest['mats'] = {
        'piso_cirurgia': {'tex': 'piso_cirurgia.jpg'}, 'piso_corredor': {'tex': 'piso_corredor.jpg'}, 'forro': {'tex': 'forro.jpg'},
        **{'azulejo_' + r: {'tex': 'azulejo_%s.jpg' % r} for r in 'psk'}, **{'tinta_' + r: {'tex': 'tinta_%s.jpg' % r} for r in 'psk'},
        **{k: {'tex': k + '.jpg', 'emit': 2.5 if k == 'sign_saida' else (.4 if k == 'keypad' else 0)} for k in DECAL_MATS},
    }

# ---------------------------------------------------------------- planta para o jogo (colisão, portas, alvos)
manifest['plan'] = {
    'rooms': {r: {k: R[k] for k in ('x0', 'x1', 'y0', 'y1', 'h')} for r, R in ROOMS.items()},
    'obst': OBST, 'doors': DOORS, 'targets': HG['TARGETS'],
}
with open(os.path.join(OUT, 'cena.json'), 'w', encoding='utf-8') as f: json.dump(manifest, f, separators=(',', ':'))
print('PRONTO', OUT)
