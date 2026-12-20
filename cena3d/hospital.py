# Escape 42 · ala cirúrgica anos 90 — cena 3D procedural para renders 360°
# uso: blender -b -P hospital.py -- <saida> <largura> <amostras> [nós separados por vírgula] [--save arquivo.blend]
import bpy, bmesh, math, os, sys, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, 'tex')
MOD = os.path.join(ROOT, 'models')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if len(argv) > 0 else os.path.join(ROOT, 'render')
WIDTH = int(argv[1]) if len(argv) > 1 else 1024
SAMPLES = int(argv[2]) if len(argv) > 2 else 32
ONLY = argv[3].split(',') if len(argv) > 3 and argv[3] not in ('all', '') else None
SAVE = argv[argv.index('--save') + 1] if '--save' in argv else None

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- planta (metros, +Y = norte)
H_S, H_P, H_K = 3.0, 2.8, 2.8           # pé-direito: cirurgia, preparo, corredor
S = dict(x0=-3.2, x1=3.2, y0=-3.0, y1=3.2)  # sala de cirurgia
P = dict(x0=-2.0, x1=2.0, y0=-7.0, y1=-3.2) # sala de preparo
K = dict(x0=-8.0, x1=8.0, y0=3.4, y1=5.6)   # corredor
T = 0.2                                     # espessura das paredes

# pontos de câmera a cada 80 cm, longe das paredes e dos móveis (o jogo anda de um para o outro)
OBST = {
    'p': [(-2, -1.45, -6.3, -4), (-1.08, -.72, -5.18, -4.82), (1.5, 2, -4.9, -3.5), (1.6, 2, -6.6, -5.2), (.5, 1.5, -7, -6.4)],
    's': [(-.35, .35, -1.0, 1.32), (-.85, .85, .05, .22), (-1.31, -.59, 1.23, 1.97), (.62, 1.18, -.82, -.38), (1.2, 2.3, -2.5, -1.9),
          (-.98, -.42, -.93, -.37), (-3.2, -2.58, -2.2, 2.4), (-2.85, -2.35, 2.18, 3.32), (2.3, 3.2, -.4, .9), (2.8, 3.1, -1.4, -1.1), (2.22, 2.58, .72, 1.08)],
    'k': [(1.0, 3.0, 4.9, 5.6), (-6.75, -5.65, 4.74, 5.56), (5.9, 7.7, 5.0, 5.6)],
}
# pontos a cada 40 cm (o nome vem da posição em decímetros: s8_-16 = x 0,8 m, y -1,6 m)
STEP = .4
rng = lambda a, b: [round(a + STEP * i, 2) for i in range(int(round((b - a) / STEP)) + 1)]
GRID = {
    'p': (rng(-.8, .8), rng(-6.4, -4.0)),
    's': (rng(-2.4, 2.4), rng(-2.4, 2.4)),
    'k': (rng(-7.2, 7.2), [4.3]),
}
def free(r, x, y, pad=.3):
    return not any(a - pad < x < b + pad and c - pad < y < d + pad for (a, b, c, d) in OBST[r])
NODES = {}
for r, (xs, ys) in GRID.items():
    for y in ys:
        for x in xs:
            if free(r, x, y): NODES['%s%d_%d' % (r, round(x * 10), round(y * 10))] = (x, y)
DEPTH = '--depth' in argv
EYE = 1.6

# ---------------------------------------------------------------- materiais
def img(name, non_color=False):
    p = os.path.join(TEX, name)
    im = bpy.data.images.load(p, check_existing=True)
    if non_color: im.colorspace_settings.name = 'Non-Color'
    return im

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs

def flat(name, col, rough=.5, metal=0., emit=None, estr=0., alpha=None, transm=0., coat=0.):
    m, nt, bs = new_mat(name)
    bs.inputs['Base Color'].default_value = (*col, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if emit: bs.inputs['Emission Color'].default_value = (*emit, 1); bs.inputs['Emission Strength'].default_value = estr
    if transm: bs.inputs['Transmission Weight'].default_value = transm; bs.inputs['IOR'].default_value = 1.45
    if coat: bs.inputs['Coat Weight'].default_value = coat
    if alpha is not None: bs.inputs['Alpha'].default_value = alpha
    return m

def box_tex(nt, image, scale, coords, non_color=False):
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    nt.links.new(coords, mp.inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(image, non_color); t.projection = 'BOX'; t.projection_blend = .25
    nt.links.new(mp.outputs[0], t.inputs[0])
    return t

def pbr_tinted(name, base, scale, lo, hi, rough_k=1., nor=.4, spec_rough=None):
    """textura PBR com a cor remapeada pela luminância entre lo e hi (cores limpas de hospital)"""
    m, nt, bs = new_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    d = box_tex(nt, base + '_diff.jpg', scale, tc)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*lo, 1); ramp.color_ramp.elements[1].color = (*hi, 1)
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(d.outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bs.inputs['Base Color'])
    r = box_tex(nt, base + '_rough.jpg', scale, tc, True)
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_k
    nt.links.new(r.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], bs.inputs['Roughness'])
    n = box_tex(nt, base + '_nor.jpg', scale, tc, True)
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nor
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    return m

def wall_mat(name, tile_col, paint_col, split=1.4):
    """azulejo até 1,4 m, tinta acima — o padrão de hospital dos anos 90"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    # azulejo 15x15
    tile = nt.nodes.new('ShaderNodeBsdfPrincipled')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.squash_frequency = 1
    br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .15; br.inputs['Row Height'].default_value = .15
    br.inputs['Mortar Size'].default_value = .004; br.inputs['Mortar Smooth'].default_value = .3
    br.inputs['Color1'].default_value = (*tile_col, 1); br.inputs['Color2'].default_value = (*[c * .96 for c in tile_col], 1)
    br.inputs['Mortar'].default_value = (.62, .62, .6, 1)
    # tijolo usa X/Y: gira para a parede usar (x+y, z)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc, sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; nt.links.new(sep.outputs[0], add.inputs[0]); nt.links.new(sep.outputs[1], add.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[2], comb.inputs[1])
    nt.links.new(comb.outputs[0], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], tile.inputs['Base Color'])
    tile.inputs['Roughness'].default_value = .18; tile.inputs['Coat Weight'].default_value = .3
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .25; bump.inputs['Distance'].default_value = .002
    nt.links.new(br.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], tile.inputs['Normal'])
    # tinta (reboco leve)
    paint = nt.nodes.new('ShaderNodeBsdfPrincipled')
    d = box_tex(nt, 'plaster_grey_04_diff.jpg', 2.0, tc)
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(d.outputs[0], bw.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .25; ramp.color_ramp.elements[1].position = .75
    ramp.color_ramp.elements[0].color = (*[c * .9 for c in paint_col], 1); ramp.color_ramp.elements[1].color = (*paint_col, 1)
    nt.links.new(bw.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], paint.inputs['Base Color'])
    paint.inputs['Roughness'].default_value = .75
    n = box_tex(nt, 'plaster_grey_04_nor.jpg', 2.0, tc, True)
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .15
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], paint.inputs['Normal'])
    # mistura pela altura
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = split
    nt.links.new(sep.outputs[2], lt.inputs[0])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lt.outputs[0], mix.inputs[0]); nt.links.new(paint.outputs[0], mix.inputs[1]); nt.links.new(tile.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m

def ceil_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.squash_frequency = 1
    br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .625; br.inputs['Row Height'].default_value = .625
    br.inputs['Mortar Size'].default_value = .012; br.inputs['Mortar Smooth'].default_value = 0
    br.inputs['Color1'].default_value = (.82, .82, .79, 1); br.inputs['Color2'].default_value = (.8, .8, .77, 1); br.inputs['Mortar'].default_value = (.6, .6, .58, 1)
    nt.links.new(tc, br.inputs['Vector']); nt.links.new(br.outputs['Color'], bs.inputs['Base Color'])
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 300
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .08
    nt.links.new(ns.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = .9
    return m

def img_mat(name, image, emit=0., rough=.5):
    m, nt, bs = new_mat(name)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(image)
    nt.links.new(t.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(t.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = emit
    return m

M = {
    'wallS': wall_mat('parede_cirurgia', (.48, .64, .56), (.8, .83, .77)),
    'wallP': wall_mat('parede_preparo', (.78, .82, .82), (.86, .87, .82)),
    'wallK': wall_mat('parede_corredor', (.55, .66, .6), (.8, .79, .7), 1.2),
    'floorS': pbr_tinted('piso_cirurgia', 'granite_tile_03', 2.4, (.22, .27, .25), (.45, .5, .47), .55, .3),
    'floorK': pbr_tinted('piso_corredor', 'interior_tiles', 2.0, (.3, .28, .24), (.58, .54, .46), .6, .3),
    'ceil': ceil_mat('forro'),
    'steel': flat('inox', (.78, .78, .76), .22, 1.),
    'steelB': flat('inox_escovado', (.7, .7, .68), .38, 1.),
    'chrome': flat('cromado', (.9, .9, .9), .08, 1.),
    'door': flat('porta', (.66, .73, .7), .45, coat=.2),
    'doorMain': flat('porta_principal', (.58, .66, .7), .42, coat=.2),
    'frame': flat('batente', (.8, .81, .79), .35, .3),
    'glass': flat('vidro', (.92, .96, .95), .02, transm=1.),
    'rubber': flat('borracha', (.05, .05, .05), .7),
    'pad': flat('estofado', (.12, .28, .3), .45, coat=.15),
    'cream': flat('creme', (.82, .8, .72), .4),
    'whiteP': flat('branco', (.88, .88, .86), .35),
    'grayP': flat('cinza_pintado', (.36, .38, .4), .4, .2),
    'safe': flat('cofre', (.3, .32, .3), .38, .35),
    'screen': flat('tela', (.02, .05, .04), .2, emit=(.15, .55, .3), estr=1.2),
    'panelL': flat('luminaria', (.95, .95, .92), .3, emit=(1., .98, .93), estr=9.),
    'lampOff': flat('foco', (.95, .95, .92), .2, emit=(1., .97, .9), estr=2.5),
    'blueCyl': flat('cilindro_azul', (.08, .2, .55), .3, .2),
    'greenCyl': flat('cilindro_verde', (.1, .45, .2), .3, .2),
    'bag': flat('soro', (.9, .93, .95), .1, transm=.7),
    'board': flat('prancheta', (.42, .3, .2), .6),
    'xray': flat('negatoscopio', (.9, .92, .95), .2, emit=(.85, .9, 1.), estr=3.),
    'film': flat('filme', (.08, .1, .12), .15, alpha=1.),
    'rail': flat('corrimao', (.55, .5, .42), .4, coat=.3),
    'redLed': flat('led', (1, .1, .05), .3, emit=(1, .1, .05), estr=6.),
    'sink': flat('pia', (.75, .75, .73), .2, 1.),
    'mirror': flat('espelho', (.62, .66, .68), .35, 1.),  # reflexo nítido não dá para assar: espelho fosco, sem chuvisco
    'towel': flat('papel', (.9, .9, .86), .8),
}
for k, f in [('sign_cc', 'sign_cc.png'), ('sign_saida', 'sign_saida.png'), ('sign_preparo', 'sign_preparo.png'), ('sign_sala1', 'sign_sala1.png'),
             ('sign_raiox', 'sign_raiox.png'), ('sign_uti', 'sign_uti.png'), ('sign_escada', 'sign_escada.png'), ('sign_silencio', 'sign_silencio.png'),
             ('keypad', 'keypad.png'), ('paper', 'clip_paper.png')]:
    M[k] = img_mat(k, f, emit=2.5 if k == 'sign_saida' else (.4 if k == 'keypad' else 0.), rough=.4)

# ---------------------------------------------------------------- geometria
def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    if bevel:
        b = ob.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return ob

def cyl(name, x, y, z0, z1, r, mat, verts=32, axis='Z'):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=1)
    for v in bm.verts:
        v.co.z += .5
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    L = z1 - z0
    if axis == 'Z': ob.location = (x, y, z0); ob.scale = (1, 1, L)
    elif axis == 'X': ob.location = (z0, x, y); ob.rotation_euler = (0, math.pi / 2, 0); ob.scale = (1, 1, L)
    elif axis == 'Y': ob.location = (x, z0, y); ob.rotation_euler = (-math.pi / 2, 0, 0); ob.scale = (1, 1, L)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def plane_y(name, x, y, z, w, h, mat, face=1):
    """placa vertical na parede norte/sul (face=+1 olha para +Y)"""
    me = bpy.data.meshes.new(name)
    vs = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
    if face > 0: vs = [(x + w / 2, y, z - h / 2), (x - w / 2, y, z - h / 2), (x - w / 2, y, z + h / 2), (x + w / 2, y, z + h / 2)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = c
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    return ob

def plane_x(name, x, y, z, w, h, mat, face=1):
    """placa vertical na parede leste/oeste (face=+1 olha para +X)"""
    me = bpy.data.meshes.new(name)
    if face < 0: vs = [(x, y + w / 2, z - h / 2), (x, y - w / 2, z - h / 2), (x, y - w / 2, z + h / 2), (x, y + w / 2, z + h / 2)]
    else: vs = [(x, y - w / 2, z - h / 2), (x, y + w / 2, z - h / 2), (x, y + w / 2, z + h / 2), (x, y - w / 2, z + h / 2)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = c
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    return ob

def cut(ob, cutter):
    mod = ob.modifiers.new('cut_' + cutter.name, 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter; mod.solver = 'EXACT'
    cutter.hide_render = True; cutter.display_type = 'WIRE'
    return mod

def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        if m.type == 'BOOLEAN': bpy.ops.object.modifier_apply(modifier=m.name)

def room_shell(name, R, h, wall, floor, extra_walls=True):
    x0, x1, y0, y1 = R['x0'], R['x1'], R['y0'], R['y1']
    box(name + '_piso', x0 - T, x1 + T, y0 - T, y1 + T, -.1, 0, floor)
    box(name + '_forro', x0 - T, x1 + T, y0 - T, y1 + T, h, h + .1, M['ceil'])
    w = {
        'S': box(name + '_pS', x0 - T, x1 + T, y0 - T, y0, 0, h, wall),
        'N': box(name + '_pN', x0 - T, x1 + T, y1, y1 + T, 0, h, wall),
        'W': box(name + '_pW', x0 - T, x0, y0, y1, 0, h, wall),
        'E': box(name + '_pE', x1, x1 + T, y0, y1, 0, h, wall),
    }
    # rodapé e faixa de proteção (bate-maca) em inox/creme
    for k, ob in w.items(): pass
    return w

def rails(R, z, mat, thick=.02, hgt=.12, skip=()):
    x0, x1, y0, y1 = R['x0'], R['x1'], R['y0'], R['y1']
    out = []
    if 'S' not in skip: out.append(box('faixaS', x0, x1, y0, y0 + thick, z, z + hgt, mat))
    if 'N' not in skip: out.append(box('faixaN', x0, x1, y1 - thick, y1, z, z + hgt, mat))
    if 'W' not in skip: out.append(box('faixaW', x0, x0 + thick, y0, y1, z, z + hgt, mat))
    if 'E' not in skip: out.append(box('faixaE', x1 - thick, x1, y0, y1, z, z + hgt, mat))
    return out

# --- cascas
wS = room_shell('cir', S, H_S, M['wallS'], M['floorS'])
wP = room_shell('pre', P, H_P, M['wallP'], M['floorS'])
wK = room_shell('cor', K, H_K, M['wallK'], M['floorK'])
# piso entre preparo e cirurgia / cirurgia e corredor (vão das portas)
box('soleira1', -.6, .6, -3.2, -3.0, -.1, .005, M['steelB'])
box('soleira2', -1.0, 1.0, 3.2, 3.4, -.1, .005, M['steelB'])

# --- portas: furos
def door_hole(name, x, yA, yB, w, h):
    return box(name, x - w / 2, x + w / 2, yA - .1, yB + .1, -.05, h, None)

h1 = door_hole('furo_preparo', 0, -3.2, -3.0, .96, 2.12)
for ob in (wS['S'], wP['N']): cut(ob, h1)
h2 = door_hole('furo_principal', 0, 3.2, 3.4, 1.64, 2.22)
for ob in (wS['N'], wK['S']): cut(ob, h2)
# portas falsas do corredor (trancadas) — sem furo, só a folha encostada
# rodapés/faixas cortados pelos vãos
rS = rails(S, .95, M['cream']); rP = rails(P, .95, M['cream']); rK = rails(K, .88, M['rail'], .06, .1)
for ob in rS + rP: cut(ob, h1); cut(ob, h2)
for ob in rK: cut(ob, h2)
bS = rails(S, 0, M['grayP'], .015, .1); bP = rails(P, 0, M['grayP'], .015, .1); bK = rails(K, 0, M['grayP'], .015, .1)
for ob in bS + bP: cut(ob, h1); cut(ob, h2)
for ob in bK: cut(ob, h2)

def frame_y(x, yA, yB, w, h, mat):
    d = .03
    box('bat_e', x - w / 2 - .05, x - w / 2, yA - d, yB + d, 0, h + .05, mat, .004)
    box('bat_d', x + w / 2, x + w / 2 + .05, yA - d, yB + d, 0, h + .05, mat, .004)
    box('bat_t', x - w / 2 - .05, x + w / 2 + .05, yA - d, yB + d, h, h + .05, mat, .004)

def leaf(name, x0, x1, yc, h, mat, window='rect', handle=None, plate=True):
    """folha de porta com visor de vidro, chute em inox e puxador"""
    th = .045
    L = box(name, x0, x1, yc - th / 2, yc + th / 2, .01, h, mat, .006)
    cx = (x0 + x1) / 2
    if window is None: pass
    elif window == 'rect':
        c = box(name + '_vh', cx - .14, cx + .14, yc - .1, yc + .1, 1.25, 1.75, None); cut(L, c)
        box(name + '_v', cx - .14, cx + .14, yc - .004, yc + .004, 1.25, 1.75, M['glass'])
        for s in (-1, 1):
            box(name + '_vm', cx - .16, cx + .16, yc + s * th / 2 - .006, yc + s * th / 2 + .006, 1.23, 1.25, M['steelB'])
            box(name + '_vm2', cx - .16, cx + .16, yc + s * th / 2 - .006, yc + s * th / 2 + .006, 1.75, 1.77, M['steelB'])
    elif window == 'round':
        c = cyl(name + '_vh', cx, yc - .1, 0, .2, .17, None, 48, 'Y'); c.location = (cx, yc - .1, 1.5); cut(L, c)
        g = cyl(name + '_v', cx, yc - .004, 0, .008, .17, M['glass'], 48, 'Y'); g.location = (cx, yc - .004, 1.5)
        for s in (-1, 1):
            r = cyl(name + '_aro', cx, 0, 0, .012, .19, M['steelB'], 48, 'Y'); r.location = (cx, yc + s * (th / 2 + .006) - .006, 1.5)
            hole = cyl(name + '_aroh', cx, 0, 0, .05, .165, None, 48, 'Y'); hole.location = (cx, yc + s * (th / 2) - .025, 1.5); cut(r, hole)
    if plate:
        for s in (-1, 1): box(name + '_chute', x0 + .02, x1 - .02, yc + s * (th / 2 + .002) - .002, yc + s * (th / 2 + .002) + .002, .02, .32, M['steelB'])
    return L

# porta simples preparo <-> cirurgia (fechada)
frame_y(0, -3.2, -3.0, .96, 2.12, M['frame'])
leaf('porta_preparo', -.47, .47, -3.1, 2.1, M['door'], 'rect')
for s in (-1, 1):  # maçaneta alavanca
    y = -3.1 + s * .045
    cyl('maca_base', .36, y, 0, .02, .025, M['chrome'], 24, 'Y').location = (.36, y + (0 if s > 0 else -.02), 1.02)
    box('maca', .2, .38, y + s * .035 - .01, y + s * .035 + .01, 1.01, 1.03, M['chrome'], .005)

# porta dupla principal (fechada) com visores redondos e placas de empurrar
frame_y(0, 3.2, 3.4, 1.64, 2.22, M['frame'])
leaf('porta_main_e', -.81, -.005, 3.3, 2.2, M['doorMain'], 'round')
leaf('porta_main_d', .005, .81, 3.3, 2.2, M['doorMain'], 'round')
for xx in (-.12, .12):
    for s in (-1, 1):
        box('placa_emp', xx - .06, xx + .06, 3.3 + s * .027 - .002, 3.3 + s * .027 + .002, .95, 1.35, M['steelB'])
box('borracha_meio', -.005, .005, 3.27, 3.33, .01, 2.2, M['rubber'])

# ---------------------------------------------------------------- iluminação
def ceiling_light(x, y, h, w=1.22, d=.6, power=110., horiz='X'):
    if horiz == 'Y': w, d = d, w
    box('luz_caixa', x - w / 2 - .03, x + w / 2 + .03, y - d / 2 - .03, y + d / 2 + .03, h - .02, h + .01, M['whiteP'])
    box('luz_difusor', x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - .03, h - .02, M['panelL'])
    l = bpy.data.lights.new('area', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = d; l.energy = power
    l.color = (1., .97, .9); l.spread = math.radians(140)
    o = bpy.data.objects.new('area', l); o.location = (x, y, h - .05); sc.collection.objects.link(o)

for x in (-1.6, 1.6):
    for y in (-1.6, 1.8): ceiling_light(x, y, H_S, power=150)
ceiling_light(0, -5.1, H_P, power=120); ceiling_light(0, -3.9, H_P, power=80)
for x in (-6.5, -3.2, 0, 3.2, 6.5): ceiling_light(x, 4.5, H_K, horiz='Y', power=95)

# ---------------------------------------------------------------- sala de cirurgia
# mesa cirúrgica
box('mesa_base', -.32, .32, -.55, .55, 0, .06, M['steelB'], .01)
box('mesa_col', -.16, .16, -.22, .22, .06, .72, M['cream'], .02)
box('mesa_tampo', -.3, .3, -1.0, 1.0, .72, .8, M['steelB'], .01)
box('mesa_colch', -.28, .28, -.98, .98, .8, .89, M['pad'], .03)
box('mesa_cab', -.24, .24, 1.0, 1.32, .74, .85, M['pad'], .03)
for s in (-1, 1): box('mesa_trilho', s * .31 - .01, s * .31 + .01, -.95, .95, .74, .77, M['chrome'], .003)
# braços laterais
for s in (-1, 1): box('mesa_braco', s * .3, s * .85, .05, .22, .8, .86, M['pad'], .02)

# foco cirúrgico (desligado, levemente aceso)
cyl('foco_base', 0, 0, H_S - .08, H_S, .18, M['whiteP'])
cyl('foco_tubo', 0, 0, H_S - .55, H_S - .08, .035, M['whiteP'])
box('foco_braco1', 0, .55, -.03, .03, H_S - .6, H_S - .54, M['whiteP'], .01)
box('foco_braco2', -.6, 0, -.03, .03, H_S - .75, H_S - .69, M['whiteP'], .01)
cyl('foco_haste1', .55, 0, 2.05, H_S - .54, .025, M['whiteP'])
cyl('foco_haste2', -.6, 0, 2.2, H_S - .69, .025, M['whiteP'])
for (x, z, r) in ((.55, 1.92, .36), (-.6, 2.08, .3)):
    cyl('foco_cupula', x, 0, z, z + .14, r, M['whiteP'], 48)
    cyl('foco_lente', x, 0, z - .01, z, r * .85, M['lampOff'], 48)

# aparelho de anestesia (cabeceira, norte-oeste)
ax, ay = -.95, 1.55
box('anest_corpo', ax - .32, ax + .32, ay - .28, ay + .28, .12, 1.05, M['cream'], .02)
box('anest_mesa', ax - .36, ax + .36, ay - .32, ay + .32, 1.05, 1.08, M['steelB'], .005)
box('anest_monitor', ax - .22, ax + .22, ay - .05, ay + .05, 1.35, 1.68, M['grayP'], .01)
box('anest_tela', ax - .18, ax + .18, ay - .055, ay - .05, 1.39, 1.64, M['screen'])
box('anest_haste', ax - .02, ax + .02, ay - .02, ay + .02, 1.08, 1.35, M['grayP'])
for i, (dx, m) in enumerate(((-.2, M['blueCyl']), (-.06, M['greenCyl']), (.08, M['blueCyl']))):
    cyl('cilindro', ax + dx, ay + .34, .05, .75, .055, m, 24)
    cyl('cil_val', ax + dx, ay + .34, .75, .82, .02, M['chrome'], 12)
for (dx, dy) in ((-.28, -.24), (.28, -.24), (-.28, .24), (.28, .24)):
    cyl('rodizio', ax + dx, ay + dy, 0, .12, .04, M['rubber'], 12)
box('anest_gaveta1', ax - .3, ax + .3, ay - .285, ay - .28, .45, .65, M['whiteP'], .004)
box('anest_gaveta2', ax - .3, ax + .3, ay - .285, ay - .28, .7, .9, M['whiteP'], .004)

# mesa de instrumental (Mayo) e mesa auxiliar
cyl('mayo_haste', .9, -.6, 0, .95, .025, M['chrome'], 16)
box('mayo_base', .75, 1.05, -.75, -.45, 0, .04, M['steelB'])
box('mayo_bandeja', .62, 1.18, -.82, -.38, .95, .98, M['steel'], .005)
box('aux_tampo', 1.2, 2.3, -2.5, -1.9, .85, .88, M['steel'], .004)
box('aux_prat', 1.22, 2.28, -2.48, -1.92, .25, .27, M['steel'], .004)
for (x, y) in ((1.24, -2.46), (2.26, -2.46), (1.24, -1.94), (2.26, -1.94)): cyl('aux_pe', x, y, 0, .85, .015, M['steelB'], 12)
for i in range(5): box('instr', 1.35 + i * .07, 1.38 + i * .07, -2.4, -2.18, .88, .9, M['chrome'], .003)
box('cuba', 1.85, 2.15, -2.35, -2.05, .88, .95, M['steel'], .01)

# suporte de soro
cyl('soro_pe', -.7, -.65, .05, 2.0, .012, M['chrome'], 12)
cyl('soro_base2', -.7, -.65, 0, .05, .28, M['chrome'], 5)
box('soro_gancho', -.82, -.58, -.66, -.64, 1.98, 2.0, M['chrome'])
box('soro_bolsa', -.84, -.72, -.68, -.63, 1.7, 1.94, M['bag'], .02)

# parede oeste: armários de vidro embutidos e bancada inox
for i, y0 in enumerate((-2.2, -.6, 1.0)):
    # armário oco (fundo + laterais + topo + base) com vidro 1 cm à frente: antes era um bloco maciço com a
    # face da frente no mesmo plano do vidro e as prateleiras dentro dele -> manchas piscando na TV
    box('arm_fundo', -3.2, -3.18, y0, y0 + 1.4, 1.1, 2.3, M['whiteP'])
    for ya, yb in ((y0, y0 + .02), (y0 + 1.38, y0 + 1.4)): box('arm_lado', -3.2, -2.87, ya, yb, 1.1, 2.3, M['whiteP'])
    for za, zb in ((1.1, 1.12), (2.28, 2.3)): box('arm_tampa', -3.195, -2.87, y0 + .005, y0 + 1.395, za, zb, M['whiteP'])
    box('arm_vidro', -2.862, -2.856, y0 + .03, y0 + 1.37, 1.13, 2.27, M['glass'])
    for z in (1.45, 1.8, 2.05): box('arm_prat', -3.19, -2.88, y0 + .03, y0 + 1.37, z, z + .015, M['glass'])
    box('banc_corpo', -3.2, -2.6, y0, y0 + 1.4, .1, .85, M['steelB'], .005)
    box('banc_tampo', -3.2, -2.58, y0 - .01, y0 + 1.41, .85, .9, M['steel'], .004)
    for dz in (.2, .55): box('banc_puxador', -2.6, -2.58, y0 + .5, y0 + .9, dz + .15, dz + .17, M['chrome'])
# frascos nas prateleiras
import random
random.seed(42)
for y0 in (-2.2, -.6, 1.0):
    for z in (1.15, 1.465, 1.815):
        for j in range(random.randint(3, 6)):
            yy = y0 + .15 + random.random() * 1.1; r = .03 + random.random() * .03
            cyl('frasco', -3.0 - random.random() * .1, yy, z, z + .08 + random.random() * .12, r,
                random.choice([M['whiteP'], M['glass'], M['bag'], M['cream']]), 16)

# parede leste: cofre de controlados + prancheta + negatoscópio
sx = S['x1']
box('cofre_corpo', sx - .42, sx, -.05, .55, .95, 1.6, M['safe'], .01)
box('cofre_porta', sx - .44, sx - .42, .0, .5, 1.0, 1.55, M['safe'], .006)
kp = plane_x('cofre_teclado', sx - .445, .38, 1.32, .12, .17, M['keypad'], -1)
cyl('cofre_volante', 0, 0, 0, .03, .06, M['chrome'], 24, 'X').location = (sx - .475, .15, 1.25)
box('cofre_led', sx - .447, sx - .444, .43, .45, 1.43, 1.44, M['redLed'])
box('cofre_placa', sx - .446, sx - .444, .08, .3, 1.47, 1.52, M['whiteP'])
# prancheta pendurada ao lado
box('prancheta', sx - .02, sx - .005, -.69, -.29, 1.17, 1.69, M['board'], .004)
plane_x('prancheta_papel', sx - .022, -.49, 1.41, .37, .5, M['paper'], -1)
box('prancheta_clip', sx - .035, sx - .01, -.55, -.43, 1.64, 1.69, M['chrome'], .003)
cyl('prego', 0, 0, 0, .04, .006, M['chrome'], 8, 'X').location = (sx - .04, -.49, 1.71)
# negatoscópio
box('negat_caixa', sx - .1, sx, 1.1, 2.1, 1.35, 1.95, M['whiteP'], .01)
box('negat_tela', sx - .101, sx - .1, 1.13, 2.07, 1.38, 1.92, M['xray'])
box('negat_filme', sx - .103, sx - .101, 1.2, 1.6, 1.42, 1.88, M['film'])
# pia de lavagem rápida e lixeira
box('lixeira_pedal', sx - .4, sx - .1, -1.4, -1.1, 0, .55, M['steelB'], .02)

# parede norte (lado da cirurgia): painel 042, placa SAÍDA, relógio
plane_y('painel_principal', 1.15, 3.193, 1.35, .14, .2, M['keypad'], -1)
box('painel_caixa', 1.07, 1.23, 3.195, 3.2, 1.24, 1.46, M['grayP'], .004)
box('painel_led', 1.18, 1.2, 3.19, 3.195, 1.42, 1.435, M['redLed'])
box('saida_caixa', -.3, .3, 3.12, 3.2, 2.4, 2.62, M['whiteP'], .01)
plane_y('saida', 0, 3.119, 2.51, .5, .18, M['sign_saida'], -1)
# parede sul (lado da cirurgia): relógio e placa SILÊNCIO
cyl('relogio', 0, 0, 0, .04, .17, M['whiteP'], 48, 'Y').location = (-1.6, -3.0, 2.3)
plane_y('relogio_face', -1.6, -2.955, 2.3, .3, .3, M['whiteP'], 1)
plane_y('placa_silencio', 1.6, -2.995, 1.75, .6, .2, M['sign_silencio'], 1)
plane_y('placa_sala1', 1.0, -3.205, 2.3, .6, .15, M['sign_sala1'], -1)

# ---------------------------------------------------------------- sala de preparo
# cocho de escovação (parede oeste)
px = P['x0']
box('cocho_corpo', px, px + .55, -6.3, -4.0, .55, .9, M['sink'], .02)
box('cocho_frente', px + .5, px + .565, -6.31, -3.99, .1, .893, M['sink'], .01)  # sem faces coincidentes com o corpo (piscava na TV)
for y in (-5.75, -5.15, -4.55):
    cyl('torneira', px + .08, y, .9, 1.25, .015, M['chrome'], 12)
    box('torneira_bico', px + .08, px + .3, y - .012, y + .012, 1.23, 1.25, M['chrome'], .004)
    box('saboneteira', px, px + .08, y + .18, y + .3, 1.35, 1.55, M['whiteP'], .01)
    box('espelho', px, px + .025, y - .25, y + .25, 1.45, 1.95, M['mirror'])  # 2,5 cm da parede (6 mm piscava na TV)
box('papeleira', px, px + .1, -6.6, -6.35, 1.2, 1.5, M['whiteP'], .01)
# parede leste: estante com caixas, banco
plane_y('placa_preparo', 0, -2.995, 2.3, .6, .15, M['sign_preparo'], 1)
box('banco_assento', P['x1'] - .4, P['x1'], -6.6, -5.2, .42, .46, M['pad'], .02)
for y in (-6.5, -5.3): box('banco_pe', P['x1'] - .35, P['x1'] - .05, y - .02, y + .02, 0, .42, M['steelB'])
box('armario_aventais', P['x1'] - .5, P['x1'], -4.9, -3.5, 0, 1.9, M['cream'], .01)
box('arm_porta_div', P['x1'] - .505, P['x1'] - .5, -4.21, -4.19, .05, 1.85, M['grayP'])
for y in (-4.3, -4.1): box('arm_pux', P['x1'] - .52, P['x1'] - .505, y - .01, y + .01, .9, 1.1, M['chrome'])
box('cesto_roupa', 1.0, 1.5, -6.9, -6.4, 0, .8, M['steelB'], .02)

# ---------------------------------------------------------------- corredor
# placa acima da porta principal (lado do corredor)
plane_y('placa_cc', 0, 3.405, 2.45, 1.4, .35, M['sign_cc'], 1)
box('leitor', -1.2, -1.08, 3.4, 3.42, 1.2, 1.38, M['grayP'], .004)
plane_y('leitor_tecla', -1.14, 3.421, 1.29, .1, .14, M['keypad'], 1)
# portas trancadas na parede norte e no fundo
def fake_door(name, x, sign, wall_y=K['y1']):
    frame_y(x, wall_y - .02, wall_y, .96, 2.12, M['frame'])
    leaf(name, x - .47, x + .47, wall_y - .03, 2.1, M['door'], None)
    box(name + '_mac', x + .2, x + .38, wall_y - .08, wall_y - .06, 1.01, 1.03, M['chrome'], .005)
    plane_y(name + '_placa', x, wall_y - .005, 2.3, .6, .15, M[sign], -1)
fake_door('porta_raiox', -4.2, 'sign_raiox')
fake_door('porta_uti', 4.2, 'sign_uti')
# porta da escada (fundo oeste)
box('esc_bat', K['x0'], K['x0'] + .02, 3.95, 5.05, 0, 2.17, M['frame'])
box('esc_folha', K['x0'] + .02, K['x0'] + .06, 4.0, 5.0, .01, 2.12, M['doorMain'], .006)
box('esc_barra', K['x0'] + .06, K['x0'] + .1, 4.1, 4.9, 1.0, 1.05, M['chrome'], .01)
plane_x('esc_placa', K['x0'] + .005, 4.5, 2.35, .6, .15, M['sign_escada'], 1)
# fundo leste: janela basculante alta
box('jan_moldura', K['x1'] - .02, K['x1'], 3.9, 5.1, 1.4, 2.3, M['frame'])
box('jan_vidro', K['x1'] - .03, K['x1'] - .02, 3.95, 5.05, 1.45, 2.25, flat('vidro_fosco', (.85, .9, .92), .3, emit=(.75, .85, 1.), estr=1.5))
# cadeiras de espera e cadeira de rodas (modelos CC0 Poly Haven)
def import_model(name, loc, rot_z=0., scale=1.):
    p = os.path.join(MOD, name, name + '.gltf')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    return root

for item in [
    ('wheelchair_01', (-6.2, 5.15, 0), math.radians(110)),
    ('plastic_monobloc_chair_01', (2.0, 5.25, 0), math.pi), ('plastic_monobloc_chair_01', (2.6, 5.25, 0), math.pi),
    ('plastic_monobloc_chair_01', (1.4, 5.25, 0), math.pi + .15),
    ('metal_trash_can', (6.9, 5.3, 0), 0),
    ('wall_clock', (-2.2, 5.6, 2.25), 0),
    ('steel_frame_shelves_01', (1.0, -6.72, 0), 0, .085),
    ('metal_stool_01', (-.9, -5.0, 0), .4),
    ('metal_stool_01', (2.4, .9, 0), .2),
    ('clipboard', (-2.95, -1.5, .9), 1.2),
    ('medical_box', (1.55, -6.75, 1.0), .3),
    ('medical_box', (1.2, -6.75, .62), -.2),
    ('drawer_cabinet', (-2.6, 2.75, 0), -math.pi / 2),
]:
    try: import_model(*item)
    except Exception as e: print('MODELO FALHOU', item, e)

# ---------------------------------------------------------------- mundo / render
w = bpy.data.worlds.new('mundo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.03, .035, .04, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU?', e)
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 6
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.blur_glossy = 1.0
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -1.1
sc.render.resolution_x = WIDTH; sc.render.resolution_y = WIDTH // 2; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'

cam_d = bpy.data.cameras.new('pano'); cam_d.type = 'PANO'
try: cam_d.panorama_type = 'EQUIRECTANGULAR'
except Exception: cam_d.cycles.panorama_type = 'EQUIRECTANGULAR'
cam = bpy.data.objects.new('pano', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)   # centro da imagem olha para +Y (norte); direita = +X

# pontos de interesse para o jogo (u,v de cada alvo visto de cada nó)
TARGETS = {
    'porta_preparo': (0, -3.1, 1.1), 'porta_principal': (0, 3.3, 1.15), 'painel': (1.15, 3.19, 1.35),
    'cofre': (S['x1'] - .44, .25, 1.28), 'prancheta': (S['x1'] - .02, -.49, 1.42),
    'porta_raiox': (-4.2, K['y1'], 1.1), 'porta_uti': (4.2, K['y1'], 1.1), 'escada': (K['x0'], 4.5, 1.1),
}
os.makedirs(OUT, exist_ok=True)
# o jogo calcula sozinho a direção de cada alvo a partir destas posições (metros; +Y = norte = centro da foto)
with open(os.path.join(OUT, 'mapa.json'), 'w', encoding='utf-8') as f:
    json.dump({'eye': EYE, 'nodes': {k: [x, y] for k, (x, y) in NODES.items()}, 'targets': TARGETS}, f, separators=(',', ':'))
print('NOS', len(NODES), ' '.join(NODES))

if SAVE: bpy.ops.wm.save_as_mainfile(filepath=SAVE)
if DEPTH:
    # profundidade de cada foto: distância até a primeira superfície em cada direção, numa grade 129 x 65
    # (mesma ordem dos vértices da esfera do jogo). O jogo molda a esfera com isto, então móveis e paredes
    # ficam no lugar certo quando a câmera anda entre uma foto e outra. uint16 em centímetros.
    import struct
    dg = bpy.context.evaluated_depsgraph_get()
    LO, LA = 128, 64
    def dist(o, lat, lon):
        d = Vector((math.cos(lat) * math.sin(lon), math.cos(lat) * math.cos(lon), math.sin(lat)))
        hit, loc, *_ = sc.ray_cast(dg, o, d)
        return (loc - o).length if hit else 30.0
    for n, (x, y) in NODES.items():
        if ONLY and n not in ONLY: continue
        fp = os.path.join(OUT, n + '.bin')
        if os.path.exists(fp): continue
        o = Vector((x, y, EYE)); out = []
        dl, dn = math.pi / LA * .5, math.pi * 2 / LO * .5
        for j in range(LA + 1):
            lat = math.pi / 2 - j / LA * math.pi
            for i in range(LO + 1):
                lon = i / LO * 2 * math.pi - math.pi
                # o mais perto entre o centro e 4 vizinhos: bordas dos móveis ficam do lado do móvel
                m = min(dist(o, lat + a, lon + b) for a, b in ((0, 0), (dl, 0), (-dl, 0), (0, dn), (0, -dn)))
                out.append(max(10, min(6000, int(m * 100))))
        with open(fp, 'wb') as f: f.write(struct.pack('<%dH' % len(out), *out))
        print('DEPTH OK', n)
    sys.exit(0)
for n, (x, y) in NODES.items():
    if ONLY and n not in ONLY: continue
    if os.path.exists(os.path.join(OUT, n + '.png')): continue  # retoma de onde parou
    cam.location = (x, y, EYE)
    sc.render.filepath = os.path.join(OUT, n + '.png')
    bpy.ops.render.render(write_still=True)
    print('RENDER OK', n)
