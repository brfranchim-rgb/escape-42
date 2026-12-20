# Escape 42 · Sala do detetive: assa a luz (Cycles) e exporta para o motor da TV (mesmo formato do assar.py do hospital).
# Casca (paredes, piso, forro, decalques): textura repetida nítida x mapa de luz. Móveis: cor final assada num atlas.
# Peças que se mexem no jogo (gaveta do arquivo) têm atlas próprio; tela do monitor e LED são desenhados vivos no jogo.
# uso: blender -b -P assar_detetive.py -- <saida> [luz=1024] [moveis=2048] [amostras=256] [--nobake]
#  (ou: python assar_detetive.py -- ... com o módulo bpy instalado pelo pip)
import bpy, bmesh, sys, os, math, json, struct
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
NOBAKE = '--nobake' in argv; argv = [a for a in argv if not a.startswith('--')]
OUT = os.path.abspath(argv[0] if argv else os.path.join(ROOT, '..', 'cena-detetive'))
LM_RES = int(argv[1]) if len(argv) > 1 else 1024
PR_RES = int(argv[2]) if len(argv) > 2 else 2048
SAMPLES = int(argv[3]) if len(argv) > 3 else 256
os.makedirs(OUT, exist_ok=True)
RANGE, GAMMA = 6.0, 2.4  # codificação da luz em 8 bits: v = (x / RANGE) ^ (1 / GAMMA)
RID = 'o'  # a sala (escritório)

# ---------------------------------------------------------------- monta a cena
SCN = os.path.join(ROOT, 'detetive.py')
HG = {'__name__': '__main__', '__file__': SCN}
exec(compile(open(SCN, encoding='utf-8').read(), SCN, 'exec'), HG)
sc = bpy.context.scene
ROOM = HG['ROOM']
DECAL_MATS = set(HG['DECALS'].keys())
SHELL_MAT = {'piso_taco': 'piso_taco', 'parede_tinta': 'tinta_o', 'parede_tijolo': 'tijolo', 'forro': 'forro'}

# ---------------------------------------------------------------- materiais: sem metal e sem transmissão (o bake não depende de onde se olha)
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type != 'BSDF_PRINCIPLED': continue
        met = n.inputs['Metallic']; was = met.default_value > .5 or met.is_linked
        for l in list(met.links): m.node_tree.links.remove(l)
        met.default_value = 0.
        if was:
            if not n.inputs['Base Color'].is_linked:
                c = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (c[0] * .62, c[1] * .62, c[2] * .62, 1)
            n.inputs['Roughness'].default_value = max(.45, n.inputs['Roughness'].default_value)
        if m.name != 'vidro' and n.inputs['Transmission Weight'].default_value > 0: n.inputs['Transmission Weight'].default_value = 0.

# ---------------------------------------------------------------- grupos (propriedade "grupo" de cada objeto)
groups = {}
for ob in [o for o in sc.objects if o.type == 'MESH']:
    groups.setdefault(ob.get('grupo', 'moveis'), []).append(ob)
print('GRUPOS', {k: len(v) for k, v in groups.items()})

def join(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    return ob
obj = {k: join(k, v) for k, v in groups.items()}

# faces encostadas na parede/piso e viradas para ela: ninguém vê e na TV (profundidade de 16 bits) piscam. Remove.
def hidden_faces(ob):
    R = ROOM; bm = bmesh.new(); bm.from_mesh(ob.data); dead = []
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        if (abs(c.x - R['x0']) < .004 and n.x < -.9) or (abs(c.x - R['x1']) < .004 and n.x > .9) or \
           (abs(c.y - R['y0']) < .004 and n.y < -.9) or (abs(c.y - R['y1']) < .004 and n.y > .9) or \
           (abs(c.z) < .004 and n.z < -.9):
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(ob.data); bm.free()
    print('ESCONDIDAS', ob.name, len(dead))
for k in obj:
    if k == 'moveis' or k.startswith('dyn_'): hidden_faces(obj[k])

# ---------------------------------------------------------------- UV do mapa de luz / atlas
def lm_uv(ob, margin):
    me = ob.data
    lm = me.uv_layers.get('lm') or me.uv_layers.new(name='lm')
    if me.uv_layers.get('UVMap'): me.uv_layers['UVMap'].active_render = True
    else: lm.active_render = True
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0., correct_aspect=True, scale_to_bounds=True)
    try: bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method='CONCAVE')  # aproveita melhor o atlas
    except Exception as e: print('pack_islands', e)
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- assar
sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False
try:
    sc.cycles.device = 'GPU'; prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: prefs.compute_device_type = t; prefs.get_devices(); break
        except Exception: pass
    if not any(d.use for d in prefs.devices if d.type != 'CPU'): sc.cycles.device = 'CPU'
except Exception: sc.cycles.device = 'CPU'
print('DISPOSITIVO', sc.cycles.device)

def bake(ob, name, res, kind):
    img = bpy.data.images.new(name, res, res, float_buffer=True, alpha=False)
    for s in ob.material_slots:
        m = s.material
        if not m or not m.node_tree: continue
        nt = m.node_tree; n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = img
        uvn = nt.nodes.get('BAKEUV') or nt.nodes.new('ShaderNodeUVMap'); uvn.name = 'BAKEUV'; uvn.uv_map = 'lm'; nt.links.new(uvn.outputs[0], n.inputs[0])
        for o in nt.nodes: o.select = False
        n.select = True; nt.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if kind == 'luz': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True, uv_layer='lm')
    else: bpy.ops.object.bake(type='COMBINED', pass_filter={'EMIT', 'DIRECT', 'INDIRECT', 'DIFFUSE', 'TRANSMISSION'}, use_clear=True, uv_layer='lm')
    a = np.empty(res * res * 4, dtype=np.float32); img.pixels.foreach_get(a); a = a.reshape(res, res, 4)[:, :, :3]
    return a

def denoise(a):  # suaviza o ruído do Cycles sem borrar arestas fortes (média ponderada pela diferença de cor)
    s = a.copy(); acc = np.ones(a.shape[:2] + (1,), np.float32)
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
    np.save(path + '.npy', a.astype(np.float16))  # cópia em alta precisão (fora do jogo) para reajustar sem reassar

# ---------------------------------------------------------------- exporta malha (posição, uv da textura, uv do mapa de luz); divide em partes de até 65.535 vértices
def shell_key(ob, f):
    m = ob.material_slots[f.material_index].material.name if ob.material_slots else ''
    return m if m in DECAL_MATS else SHELL_MAT.get(m, m)

def export(ob, base, kind):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    lm = bm.loops.layers.uv.get('lm'); uvm = bm.loops.layers.uv.get('UVMap')
    by = {}
    for f in bm.faces: by.setdefault(shell_key(ob, f) if kind == 'shell' else 'atlas', []).append(f)
    def uv_of(key, l, n):
        co = l.vert.co
        if kind in ('decal', 'glass'):
            if uvm and kind == 'decal': u = l[uvm].uv; return (u.x, u.y)
            return (0., 0.)
        if key in DECAL_MATS: u = l[uvm].uv; return (u.x, u.y)
        if key == 'piso_taco': return (co.x / .84, co.y / .84)
        if key == 'forro': return (co.x / .625, co.y / .625)
        if key == 'tinta_o': return ((co.x if abs(n.y) > abs(n.x) else co.y) / 2.0, co.z / 2.0)
        if key == 'tijolo': return ((co.x if abs(n.y) > abs(n.x) else co.y) / .96, co.z / .96)
        return (0., 0.)
    parts = []; verts = []; vidx = {}; draws = []; idx = []
    def flush():
        nonlocal verts, vidx, draws, idx
        if not idx: return
        path = base + ('_%d' % len(parts) if kind == 'props' else '') + '.bin'
        with open(os.path.join(OUT, path), 'wb') as fp:
            fp.write(struct.pack('<II', len(verts), len(idx)))
            for (x, y, z, u, v, s, t) in verts:
                fp.write(struct.pack('<5f2H', x, y, z, u, v, int(max(0, min(1, s)) * 65535 + .5), int(max(0, min(1, t)) * 65535 + .5)))
            fp.write(struct.pack('<%dH' % len(idx), *idx))
        print('MALHA', path, len(verts), 'vértices', len(idx) // 3, 'triângulos')
        parts.append({'mesh': path, 'draws': draws}); verts = []; vidx = {}; draws = []; idx = []
    for key, fs in by.items():
        start = len(idx)
        for f in fs:
            if len(verts) > 65000:
                draws.append([key, start, len(idx) - start]); flush(); start = 0
            for l in f.loops:
                co = l.vert.co; a = uv_of(key, l, f.normal); b = l[lm].uv if lm else (0, 0)
                k = (round(co.x, 4), round(co.y, 4), round(co.z, 4), round(a[0], 4), round(a[1], 4), round(b[0], 5), round(b[1], 5))
                i = vidx.get(k)
                if i is None: i = vidx[k] = len(verts); verts.append(k)
                idx.append(i)
        draws.append([key, start, len(idx) - start])
    flush(); bm.free()
    return parts

R = {}
# casca
lm_uv(obj['casca'], .004)
if not NOBAKE: save(denoise(bake(obj['casca'], 'luz_o', LM_RES, 'luz')), os.path.join(OUT, 'luz_o.jpg'))
p = export(obj['casca'], 'luz_o', 'shell')[0]; R['casca'] = {'mesh': p['mesh'], 'tex': 'luz_o.jpg', 'draws': p['draws']}
# móveis (pode ter mais de uma malha, mesmo atlas)
lm_uv(obj['moveis'], .003)
if not NOBAKE: save(denoise(bake(obj['moveis'], 'cor_o', PR_RES, 'cor')), os.path.join(OUT, 'cor_o.jpg'))
R['moveis'] = {'tex': 'cor_o.jpg', 'meshes': [q['mesh'] for q in export(obj['moveis'], 'cor_o', 'props')]}
# peças móveis
R['dyn'] = {}
for k in [k for k in obj if k.startswith('dyn_')]:
    nm = k[4:]; lm_uv(obj[k], .004); D = HG['DYN'].get(nm, {})
    # assa com a peça ABERTA (o lado de dentro da gaveta fica iluminado como no jogo) e volta para o lugar antes de exportar
    off = Vector(D.get('axis', (0, 0, 0))) * D.get('open', 0)
    for v in obj[k].data.vertices: v.co += off
    if not NOBAKE: save(denoise(bake(obj[k], 'cor_' + nm, PR_RES // 2, 'cor')), os.path.join(OUT, 'cor_%s.jpg' % nm))
    for v in obj[k].data.vertices: v.co -= off
    p = export(obj[k], 'cor_' + nm, 'shell' if False else 'dyn')[0]
    R['dyn'][nm] = dict(HG['DYN'].get(nm, {}), mesh=p['mesh'], tex='cor_%s.jpg' % nm)
# vidro, tela e LED (sem bake)
if 'vidro' in obj: R['vidro'] = export(obj['vidro'], 'vidro_o', 'glass')[0]['mesh']
for k in ('tela', 'led'):
    if k in obj: R[k] = export(obj[k], k, 'decal')[0]['mesh']

manifest = {'range': RANGE, 'gamma': GAMMA, 'eye': HG['EYE'], 'rooms': {RID: R}, 'doors': {},
            'mats': dict({'piso_taco': {'tex': 'piso_taco.jpg'}, 'forro': {'tex': 'forro.jpg'}, 'tinta_o': {'tex': 'tinta_o.jpg'}, 'tijolo': {'tex': 'tijolo.jpg'}},
                         **{k: {'tex': k + '.jpg', 'emit': 1.6 if k == 'cidade' else 0} for k in DECAL_MATS}),
            'exp': .47, 'plan': {'rooms': {RID: {k: ROOM[k] for k in ('x0', 'x1', 'y0', 'y1', 'h')}}, 'obst': {RID: HG['OBST']}, 'targets': HG['TARGETS']}}
with open(os.path.join(OUT, 'cena.json'), 'w', encoding='utf-8') as f: json.dump(manifest, f, separators=(',', ':'))
print('PRONTO', OUT)
