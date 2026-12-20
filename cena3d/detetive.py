# Escape 42 · Sala do detetive (escritório de investigações, São Paulo, 1994) — cena 3D procedural.
# Monta a cena no Blender; quem assa a luz e exporta é o assar_detetive.py.
# Cada objeto leva a propriedade "grupo": casca (paredes, piso, forro e decalques), moveis (cor assada),
# vidro, tela (monitor, textura viva no jogo), led (luz da secretária) ou dyn_<nome> (peça que se move no jogo).
# Coordenadas: x leste, y norte, z para cima, metros. A sala vai de x -2,5..2,5 e y -2,3..2,3, pé-direito 2,85.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, 'tex_det')
GAME = os.path.join(ROOT, '..', 'cena-detetive')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

X0, X1, Y0, Y1, H = -2.5, 2.5, -2.3, 2.3, 2.85
ROOM = dict(x0=X0, x1=X1, y0=Y0, y1=Y1, h=H)
EYE = 1.6
WIN = dict(y0=.25, y1=1.85, z0=.95, z1=2.15, d=.22)  # janela na parede oeste
DOOR = dict(x=1.45, w=.9, h=2.1)                       # porta (fechada) na parede sul

# ---------------------------------------------------------------- materiais
MATS = {}
def mat(name, col, rough=.5, metal=0., emit=None, estr=0., img=None, coat=0., alpha=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    if coat: bs.inputs['Coat Weight'].default_value = coat
    if emit: bs.inputs['Emission Color'].default_value = (*emit, 1); bs.inputs['Emission Strength'].default_value = estr
    if img:
        p = img if os.path.isabs(img) else (os.path.join(TEX, img) if os.path.exists(os.path.join(TEX, img)) else os.path.join(GAME, img))
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; nt.links.new(uv.outputs[0], t.inputs[0])
        nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    MATS[name] = m; return m

def proc(name, lo, hi, rough=.5, kind='wood', scale=1., coat=0., bump=.15):
    """material com textura procedural em coordenadas do objeto (= mundo): veio de madeira, granulado de couro, pintura de aço"""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Roughness'].default_value = rough
    if coat: bs.inputs['Coat Weight'].default_value = coat
    tc = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*lo, 1); ramp.color_ramp.elements[1].color = (*hi, 1)
    if kind == 'wood':
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 * scale, 1 * scale, 7 * scale); nt.links.new(tc, mp.inputs[0])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 6; nt.links.new(mp.outputs[0], nz.inputs[0])
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 6; wv.inputs['Distortion'].default_value = 6
        wv.inputs['Detail'].default_value = 3; nt.links.new(nz.outputs['Color'], wv.inputs[0])
        mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; nt.links.new(wv.outputs['Fac'], mix.inputs[0]); mix.inputs[1].default_value = .6; nt.links.new(nz.outputs['Fac'], mix.inputs[2])
        nt.links.new(mix.outputs[0], ramp.inputs[0])
    else:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40 * scale; nz.inputs['Detail'].default_value = 8; nt.links.new(tc, nz.inputs[0])
        nt.links.new(nz.outputs['Fac'], ramp.inputs[0])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .001
            nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    nt.links.new(ramp.outputs[0], bs.inputs['Base Color'])
    MATS[name] = m; return m

def lin(h):  # cor hex sRGB -> linear
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

# cores (limpas, escritório bem cuidado)
M = dict(
    piso=mat('piso_taco', lin('#9a6a3e'), .45, coat=.3),
    tinta=mat('parede_tinta', lin('#e6dcc8'), .8),
    tijolo=mat('parede_tijolo', lin('#8a5a4a'), .85),
    forro=mat('forro', lin('#e4e2da'), .9),
    aco=proc('aco_mesa', lin('#66715f'), lin('#76816f'), .4, 'paint', 1., .2, .05),
    aco_cinza=proc('aco_cinza', lin('#878b86'), lin('#9a9e98'), .4, 'paint', 1., .2, .05),
    linoleo=mat('linoleo', lin('#3e5546'), .35),
    cromo=mat('cromo', lin('#c8c8c8'), .25, 1.),
    preto=mat('plastico_preto', lin('#1d1d1f'), .45),
    bege=mat('plastico_bege', lin('#d8d0bb'), .5),
    bege_esc=mat('plastico_bege_esc', lin('#b9b09a'), .55),
    madeira=proc('madeira', lin('#4a2a17'), lin('#7a4c2c'), .4, 'wood', 1., .4),
    madeira_clara=proc('madeira_clara', lin('#7d5432'), lin('#ad7f52'), .45, 'wood', 1.3, .3),
    couro=proc('couro', lin('#4a2416'), lin('#6a3a24'), .45, 'leather', 1., .25, .3),
    tecido=proc('tecido_casaco', lin('#8a7552'), lin('#a08a64'), .9, 'cloth', 1., 0, .2),
    feltro=mat('feltro_chapeu', lin('#3b3530'), .9),
    papel=mat('papel', lin('#efeadb'), .8),
    papel_pardo=mat('papel_pardo', lin('#c9a46a'), .8),
    tapete=mat('tapete_lado', lin('#6a2a24'), .95),
    tapete_borda=mat('tapete_borda', lin('#c8a96a'), .95),
    vaso=mat('vaso', lin('#b5643c'), .6),
    folha=mat('folha', lin('#3f6b34'), .6),
    terra=mat('terra', lin('#3a2a1e'), 1.),
    caneca=mat('caneca', lin('#f2efe6'), .3, coat=.5),
    cafe=mat('cafe', lin('#2a160c'), .2),
    abajur=mat('abajur_verde', lin('#1f5a3a'), .3, coat=.6),
    latao=mat('latao', lin('#b89a52'), .3, 1.),
    luminaria=mat('luminaria_emissao', (1, 1, 1), .5, emit=lin('#fff4e2'), estr=9.),
    lampada=mat('lampada_mesa', (1, 1, 1), .5, emit=lin('#ffd9a0'), estr=25.),
    ceu=mat('ceu', (1, 1, 1), 1., emit=lin('#dfe9f2'), estr=3.2),
    persiana=mat('persiana', lin('#ece8dc'), .5),
    vidro=mat('vidro', (.9, .95, .95), .05),
    tela_off=mat('tela_crt', lin('#20302a'), .2),
    led=mat('led', lin('#300000'), .4),
    lombadas=mat('lombadas', (1, 1, 1), .6, img='lombadas.png'),
    pastas=mat('pastas_arquivo', (1, 1, 1), .6, img='pastas.png'),
    teclas_tel=mat('teclas_tel', (1, 1, 1), .5, img='teclas_tel.png'),
    teclado_pc=mat('teclado_pc', (1, 1, 1), .5, img='teclado_pc.png'),
    lista=mat('lista_tel', lin('#e2b72c'), .6),
    caixa=mat('caixa_arquivo', lin('#cdb58c'), .8),
)
DECALS = {k: mat(k, (1, 1, 1), .7, img=k + '.jpg') for k in ('quadro', 'mapa', 'calendario', 'relogio', 'porta_vidro', 'pasta_caso', 'agenda', 'jornal', 'bloco', 'tapete')}
DECALS['cidade'] = mat('cidade', (1, 1, 1), 1., img='cidade.jpg'); _n = DECALS['cidade'].node_tree.nodes; DECALS['cidade'].node_tree.links.new(_n['Image Texture'].outputs[0], _n['Principled BSDF'].inputs['Emission Color']); _n['Principled BSDF'].inputs['Emission Strength'].default_value = 2.5

# ---------------------------------------------------------------- utilitários de geometria
def link(ob, grupo):
    sc.collection.objects.link(ob); ob['grupo'] = grupo; return ob

def box(name, x0, x1, y0, y1, z0, z1, m, grupo='moveis', bevel=0., rot=None, piv=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.)
    for v in bm.verts: v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    if rot is not None:
        c = Vector(piv) if piv else Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        R = Euler(rot).to_matrix()
        for v in bm.verts: v.co = c + R @ (v.co - c)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', profile=.5)
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); return link(ob, grupo)

def cyl(name, x, y, z0, z1, r, m, seg=16, grupo='moveis', r2=None, axis='z', cap=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=1.)
    L = z1 - z0
    for v in bm.verts:
        v.co = Vector((v.co.x + x, v.co.y + y, (v.co.z + .5) * L + z0))
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); return link(ob, grupo)

def cylx(name, x0, x1, y, z, r, m, seg=12, grupo='moveis'):
    """cilindro deitado ao longo de x"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=1.)
    for v in bm.verts: v.co = Vector(((v.co.z + .5) * (x1 - x0) + x0, v.co.x + y, v.co.y + z))
    bm.to_mesh(me); bm.free(); me.materials.append(m); return link(bpy.data.objects.new(name, me), grupo)

def tube(name, a, b, r, m, seg=8, grupo='moveis'):
    """cilindro entre os pontos a e b"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=1.)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    for v in bm.verts: v.co = a + q @ Vector((v.co.x, v.co.y, (v.co.z + .5) * L))
    bm.to_mesh(me); bm.free(); me.materials.append(m); return link(bpy.data.objects.new(name, me), grupo)

def sphere(name, c, r, m, seg=12, sz=(1, 1, 1), grupo='moveis'):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    for v in bm.verts: v.co = Vector((c[0] + v.co.x * sz[0], c[1] + v.co.y * sz[1], c[2] + v.co.z * sz[2]))
    bm.to_mesh(me); bm.free(); me.materials.append(m); return link(bpy.data.objects.new(name, me), grupo)

def quad(name, c, right, up, w, h, m, grupo='casca'):
    """retângulo com UV 0..1 (u para a direita, v para cima de quem olha)"""
    c, r, u = Vector(c), Vector(right).normalized(), Vector(up).normalized()
    pts = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.loops): uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
    me.materials.append(m); return link(bpy.data.objects.new(name, me), grupo)

def poly(name, faces_pts, m, grupo='casca'):
    vs, fs = [], []
    for f in faces_pts:
        fs.append(tuple(range(len(vs), len(vs) + len(f)))); vs += [tuple(p) for p in f]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(m)
    return link(bpy.data.objects.new(name, me), grupo)

def rect_x(x, y0, y1, z0, z1): return [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
def rect_y(y, x0, x1, z0, z1): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]

def leaf(name, base, ang, tilt, L, wd, m):
    # folha alongada com nervura (dois triângulos dobrados), saindo de base na direção ang, inclinada tilt
    d = Vector((math.cos(ang) * math.cos(tilt), math.sin(ang) * math.cos(tilt), math.sin(tilt)))
    side = Vector((-math.sin(ang), math.cos(ang), 0)); up = d.cross(side).normalized()
    b0 = Vector(base); tip = b0 + d * L - Vector((0, 0, L * .25)); mid = b0 + d * L * .5 + up * .01
    pts = [b0, mid + side * wd / 2 - up * .01, tip, mid - side * wd / 2 - up * .01, mid]
    poly(name, [[pts[0], pts[1], pts[4]], [pts[4], pts[1], pts[2]], [pts[0], pts[4], pts[3]], [pts[4], pts[2], pts[3]]], m, 'moveis')
import random as _r
RG = _r.Random(3); folha2 = mat('folha_clara', lin('#5a8a45'), .55)

# ---------------------------------------------------------------- casca: piso, forro e paredes (só o lado de dentro)
poly('esc_piso', [[(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)]], M['piso'])
poly('esc_forro', [[(X0, Y0, H), (X0, Y1, H), (X1, Y1, H), (X1, Y0, H)]], M['forro'])
poly('esc_pN', [rect_y(Y1, X0, X1, 0, H)], M['tinta'])
poly('esc_pS', [rect_y(Y0, X0, X1, 0, H)[::-1]], M['tinta'])  # vértices na ordem que deixa a face virada para dentro da sala
poly('esc_pE', [rect_x(X1, Y0, Y1, 0, H)[::-1]], M['tijolo'])
W = WIN; d = W['d']
poly('esc_pW', [rect_x(X0, Y0, W['y0'], 0, H), rect_x(X0, W['y1'], Y1, 0, H), rect_x(X0, W['y0'], W['y1'], 0, W['z0']), rect_x(X0, W['y0'], W['y1'], W['z1'], H),
                # vão da janela (espessura da parede)
                rect_y(W['y0'], X0 - d, X0, W['z0'], W['z1'])[::-1], rect_y(W['y1'], X0 - d, X0, W['z0'], W['z1']),
                [(X0 - d, W['y0'], W['z1']), (X0, W['y0'], W['z1']), (X0, W['y1'], W['z1']), (X0 - d, W['y1'], W['z1'])][::-1]], M['tinta'])

# ---------------------------------------------------------------- janela: peitoril, caixilho, vidro, persiana e o céu lá fora
box('peitoril', X0 - d, X0 + .05, W['y0'] - .06, W['y1'] + .06, W['z0'] - .035, W['z0'], M['madeira_clara'], bevel=.004)
xf = X0 - .12  # plano do caixilho
for nm, a in (('caix_b', (W['y0'], W['y1'], W['z0'], W['z0'] + .05)), ('caix_t', (W['y0'], W['y1'], W['z1'] - .05, W['z1'] - .001)),
              ('caix_l', (W['y0'], W['y0'] + .05, W['z0'] + .05, W['z1'] - .05)), ('caix_r', (W['y1'] - .05, W['y1'], W['z0'] + .05, W['z1'] - .05)),
              ('caix_m', ((W['y0'] + W['y1']) / 2 - .025, (W['y0'] + W['y1']) / 2 + .025, W['z0'] + .05, W['z1'] - .05))):
    box(nm, xf - .03, xf + .03, a[0] + .001, a[1] - .001, a[2] + .001, a[3], M['bege'])
poly('vidro_janela', [rect_x(xf, W['y0'] + .05, W['y1'] - .05, W['z0'] + .05, W['z1'] - .05)], M['vidro'], 'vidro')
quad('cidade', (X0 - .6, (W['y0'] + W['y1']) / 2, (W['z0'] + W['z1']) / 2 + .05), (0, 1, 0), (0, 0, 1), W['y1'] - W['y0'] + 1.2, W['z1'] - W['z0'] + 1.1, DECALS['cidade'])
# persiana horizontal meio aberta (lâminas inclinadas deixam passar as faixas de sol)
nb = 30; zt = W['z1'] - .06
box('persiana_topo', X0 + .005, X0 + .06, W['y0'] - .02, W['y1'] + .02, zt, zt + .05, M['persiana'])
for i in range(nb):
    z = zt - .02 - i * .034
    if z < W['z0'] + .55: break  # recolhida até a metade de baixo
    box('lamina%d' % i, X0 + .01, X0 + .055, W['y0'], W['y1'], z - .002, z + .002, M['persiana'], rot=(0, math.radians(38), 0))
box('persiana_base', X0 + .01, X0 + .055, W['y0'], W['y1'], z - .04, z - .025, M['persiana'])
for yy in (W['y0'] + .3, W['y1'] - .3): box('cordao%d' % int(yy * 10), X0 + .03, X0 + .034, yy, yy + .004, z - .03, zt, M['persiana'])

# ---------------------------------------------------------------- rodapé de madeira
rb = .085
box('rodape_n', X0 + .02, X1 - .02, Y1 - .016, Y1, 0, rb, M['madeira'])
box('rodape_s1', X0 + .02, DOOR['x'] - DOOR['w'] / 2 - .07, Y0, Y0 + .016, 0, rb, M['madeira'])
box('rodape_s2', DOOR['x'] + DOOR['w'] / 2 + .07, X1 - .02, Y0, Y0 + .016, 0, rb, M['madeira'])
box('rodape_w', X0, X0 + .016, Y0 + .02, Y1 - .02, 0, rb, M['madeira'])
box('rodape_e', X1 - .016, X1, Y0 + .02, Y1 - .02, 0, rb, M['madeira'])

# ---------------------------------------------------------------- tapete
box('tapete', -1.25, 1.25, -.55, 1.95, 0, .009, M['tapete'])
quad('tapete_topo', (0, .7, .0115), (1, 0, 0), (0, 1, 0), 2.5, 2.5, DECALS['tapete'])

# ---------------------------------------------------------------- mesa de aço (frente para o sul, onde fica a cadeira do detetive)
DX0, DX1, DY0, DY1, DZ = -.78, .78, .6, 1.38, .76
box('mesa_tampo', DX0, DX1, DY0, DY1, DZ - .035, DZ - .004, M['aco'], bevel=.006)
box('mesa_linoleo', DX0 + .03, DX1 - .03, DY0 + .03, DY1 - .03, DZ - .004, DZ, M['linoleo'])
for s, (a, b) in (('e', (DX0 + .01, DX0 + .43)), ('d', (DX1 - .43, DX1 - .01))):
    box('gaveteiro_' + s, a, b, DY0 + .03, DY1 - .02, .02, DZ - .035, M['aco'], bevel=.004)
    for k, (z0, z1) in enumerate(((.05, .3), (.31, .51), (.52, .7))):
        box('gaveta_%s%d' % (s, k), a + .015, b - .015, DY0 + .022, DY0 + .03, z0, z1 - .008, M['aco'], bevel=.003)
        box('puxador_%s%d' % (s, k), (a + b) / 2 - .06, (a + b) / 2 + .06, DY0 + .008, DY0 + .022, z1 - .05, z1 - .035, M['cromo'])
    box('pe_%s' % s, a + .01, b - .01, DY0 + .04, DY1 - .03, 0, .02, M['preto'])
box('mesa_painel', DX0 + .43, DX1 - .43, DY1 - .06, DY1 - .035, .22, DZ - .035, M['aco'])
box('mesa_gaveta_centro', DX0 + .45, DX1 - .45, DY0 + .022, DY0 + .03, DZ - .12, DZ - .04, M['aco'], bevel=.003)
box('mesa_gaveta_centro_p', -.07, .07, DY0 + .008, DY0 + .022, DZ - .09, DZ - .075, M['cromo'])

# ---------------------------------------------------------------- computador dos anos 90: gabinete deitado + monitor CRT + teclado
cx, cy = -.36, 1.12
box('pc_gabinete', cx - .22, cx + .22, cy - .2, cy + .21, DZ, DZ + .14, M['bege'], bevel=.006)
box('pc_frente', cx - .21, cx + .21, cy - .205, cy - .2, DZ + .01, DZ + .13, M['bege_esc'])
box('pc_drive', cx + .02, cx + .17, cy - .212, cy - .205, DZ + .08, DZ + .1, M['preto'])
box('pc_botao', cx - .18, cx - .15, cy - .212, cy - .205, DZ + .03, DZ + .05, M['bege'])
box('pc_led', cx - .13, cx - .12, cy - .212, cy - .205, DZ + .035, DZ + .045, mat('led_verde', (.1, .8, .2), .4, emit=(.1, 1, .2), estr=4))
mz = DZ + .14
box('mon_base', cx - .12, cx + .12, cy - .1, cy + .1, mz, mz + .025, M['bege'], bevel=.005)
box('mon_pescoco', cx - .05, cx + .05, cy - .05, cy + .05, mz + .025, mz + .06, M['bege'])
# corpo do CRT: frente larga, traseira afunilada
fz0, fz1 = mz + .055, mz + .395; fy = cy - .17
me = bpy.data.meshes.new('mon_corpo'); bm = bmesh.new()
pts = [(cx - .2, fy, fz0), (cx + .2, fy, fz0), (cx + .2, fy, fz1), (cx - .2, fy, fz1),
       (cx - .2, fy + .13, fz0), (cx + .2, fy + .13, fz0), (cx + .2, fy + .13, fz1), (cx - .2, fy + .13, fz1),
       (cx - .12, fy + .36, fz0 + .05), (cx + .12, fy + .36, fz0 + .05), (cx + .12, fy + .36, fz1 - .07), (cx - .12, fy + .36, fz1 - .07)]
V = [bm.verts.new(p) for p in pts]
for f in ((0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 8, 9, 5), (5, 9, 10, 6), (6, 10, 11, 7), (7, 11, 8, 4), (8, 11, 10, 9)):
    bm.faces.new([V[i] for i in f])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.materials.append(M['bege'])
link(bpy.data.objects.new('mon_corpo', me), 'moveis')
# moldura da tela (recuada), tela e botões
sw, sh = .31, .235; scz = (fz0 + fz1) / 2 + .012
for nm, a in (('mold_b', (cx - .2, cx + .2, fz0, scz - sh / 2)), ('mold_t', (cx - .2, cx + .2, scz + sh / 2, fz1)),
              ('mold_l', (cx - .2, cx - sw / 2, scz - sh / 2, scz + sh / 2)), ('mold_r', (cx + sw / 2, cx + .2, scz - sh / 2, scz + sh / 2))):
    box(nm, a[0], a[1], fy - .012, fy - .001, a[2], a[3], M['bege_esc'])
box('tela_fundo', cx - sw / 2, cx + sw / 2, fy - .004, fy, scz - sh / 2, scz + sh / 2, M['tela_off'])
quad('tela', (cx, fy - .007, scz), (1, 0, 0), (0, 0, 1), sw - .012, sh - .01, M['tela_off'], 'tela')
box('mon_botao', cx + .14, cx + .17, fy - .016, fy - .012, fz0 + .012, fz0 + .026, M['bege'])
box('mon_logo', cx - .04, cx + .04, fy - .016, fy - .012, fz0 + .012, fz0 + .02, M['aco_cinza'])
# teclado com teclas (textura) e mouse
kx, ky = -.33, .76
box('teclado', kx - .23, kx + .23, ky - .085, ky + .085, DZ, DZ + .026, M['bege'], bevel=.004)
quad('teclado_teclas', (kx, ky + .003, DZ + .033), (1, 0, 0), (0, 1, 0), .43, .145, M['teclado_pc'], 'moveis')
box('mousepad', -.05, .17, .66, .86, DZ, DZ + .003, mat('mousepad', lin('#2b3a63'), .8))
sphere('mouse', (.06, .76, DZ + .012), .03, M['bege'], 10, (1, 1.6, .55))
tube('fio_teclado', (kx, ky + .085, DZ + .01), (cx - .05, cy - .2, DZ + .005), .004, M['bege_esc'], 6)

# ---------------------------------------------------------------- telefone de mesa e secretária eletrônica
px, py = .53, .8
me = bpy.data.meshes.new('tel_base'); bm = bmesh.new()
pts = [(px - .1, py - .09, DZ), (px + .1, py - .09, DZ), (px + .1, py + .1, DZ), (px - .1, py + .1, DZ),
       (px - .09, py - .08, DZ + .035), (px + .09, py - .08, DZ + .035), (px + .09, py + .09, DZ + .08), (px - .09, py + .09, DZ + .08)]
V = [bm.verts.new(p) for p in pts]
for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([V[i] for i in f])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.materials.append(M['preto']); link(bpy.data.objects.new('tel_base', me), 'moveis')
ang = math.atan2(.045, .17)
quad('tel_teclas', (px, py - .025, DZ + .054), (1, 0, 0), (0, math.cos(ang), math.sin(ang)), .13, .1, M['teclas_tel'], 'moveis')
# monofone no gancho
for s in (-1, 1): box('tel_gancho%d' % s, px + s * .075 - .015, px + s * .075 + .015, py + .02, py + .08, DZ + .06, DZ + .09, M['preto'])
cylx('fone_cabo', px - .11, px + .11, py + .05, DZ + .1, .016, M['preto'], 12)
for s in (-1, 1): sphere('fone_conc%d' % s, (px + s * .1, py + .05, DZ + .095), .03, M['preto'], 12, (1, 1.15, .75))
tube('fio_tel', (px - .1, py + .02, DZ + .02), (px - .16, py + .12, DZ + .004), .006, M['preto'], 6)
ax, ay = .53, 1.1
box('secretaria', ax - .11, ax + .11, ay - .08, ay + .08, DZ, DZ + .055, M['preto'], bevel=.004)
box('sec_fita', ax - .07, ax + .03, ay - .04, ay + .04, DZ + .055, DZ + .058, M['aco_cinza'])
for i in range(4): box('sec_botao%d' % i, ax - .09 + i * .035, ax - .065 + i * .035, ay - .078, ay - .07, DZ + .012, DZ + .025, M['aco_cinza'])
quad('led_secretaria', (ax + .075, ay - .0815, DZ + .03), (1, 0, 0), (0, 0, 1), .014, .014, M['led'], 'led')
box('sec_led_moldura', ax + .065, ax + .085, ay - .081, ay - .078, DZ + .02, DZ + .04, M['preto'])

# ---------------------------------------------------------------- abajur verde de banqueiro
lx, ly = .55, 1.29
cyl('abajur_base', lx, ly, DZ, DZ + .02, .075, M['latao'], 20)
cyl('abajur_haste', lx, ly, DZ + .02, DZ + .33, .009, M['latao'], 10)
tube('abajur_braco', (lx, ly, DZ + .33), (lx - .12, ly - .04, DZ + .36), .008, M['latao'], 8)
me = bpy.data.meshes.new('cupula'); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=.07, radius2=.03, depth=.12)
for v in bm.verts: v.co = Vector((v.co.z * .0 + v.co.x, v.co.y, v.co.z))
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-90), 3, 'X'))
for v in bm.verts: v.co = Vector((v.co.x * 1.0 + lx - .12, v.co.y * .9 + ly - .04, v.co.z * .55 + DZ + .335))
bm.to_mesh(me); bm.free(); me.materials.append(M['abajur']); link(bpy.data.objects.new('cupula', me), 'moveis')
sphere('lampada', (lx - .12, ly - .04, DZ + .32), .022, M['lampada'], 10)

# ---------------------------------------------------------------- papéis da mesa: pasta do caso, agenda, pilha de pastas, caneca, bloco
def folder(name, x, y, w, h, ang, top_mat, z=DZ, thick=.012):
    box(name, x - w / 2, x + w / 2, y - h / 2, y + h / 2, z, z + thick, M['papel_pardo'], rot=(0, 0, ang), piv=(x, y, z))
    r = Vector((math.cos(ang), math.sin(ang), 0)); u = Vector((-math.sin(ang), math.cos(ang), 0))
    quad(name + '_capa', (x, y, z + thick + .0025), r, u, w - .006, h - .006, top_mat)
folder('pasta_caso', .2, .82, .24, .31, math.radians(-8), DECALS['pasta_caso'])
for i, (pxo, pyo, a) in enumerate(((.01, 0, 4), (-.01, .01, -3), (.012, -.006, 7))):
    box('pasta_caso_folha%d' % i, .2 - .11 + pxo, .2 + .11 + pxo, .82 - .145 + pyo, .82 + .145 + pyo, DZ + .004 + i * .002, DZ + .0055 + i * .002, M['papel'], rot=(0, 0, math.radians(a - 8)), piv=(.2, .82, DZ))
folder('agenda', .2, 1.16, .16, .22, math.radians(12), DECALS['agenda'], thick=.022)
for i in range(7):
    a = math.radians(-6 + i * 3.5); t = .018 if i % 3 else .03
    box('pilha%d' % i, -.12, .12, 1.09, 1.36, DZ + .002 + i * .024, DZ + i * .024 + .022, M['papel_pardo'] if i % 2 else mat('pasta_azul', lin('#3d5a80'), .7), rot=(0, 0, a), piv=(0, 1.225, DZ))
cyl('caneca', -.07, .98, DZ, DZ + .095, .04, M['caneca'], 16)
cyl('cafe', -.07, .98, DZ + .075, DZ + .08, .036, M['cafe'], 16)
tube('alca_a', (-.11, .98, DZ + .075), (-.13, .98, DZ + .06), .006, M['caneca'], 6); tube('alca_b', (-.13, .98, DZ + .06), (-.13, .98, DZ + .035), .006, M['caneca'], 6); tube('alca_c', (-.13, .98, DZ + .035), (-.11, .98, DZ + .022), .006, M['caneca'], 6)
box('bloco_base', .64, .74, .62, .72, DZ, DZ + .012, M['papel'])
quad('bloco', (.69, .67, DZ + .0145), (1, 0, 0), (0, 1, 0), .095, .095, DECALS['bloco'])
tube('caneta', (.61, .64, DZ + .005), (.6, .76, DZ + .005), .0045, mat('caneta', lin('#1b2f7a'), .3), 6)

# ---------------------------------------------------------------- cadeira do detetive (giratória de couro, de frente para a mesa)
chx, chy = .05, .22
cyl('cad_coluna', chx, chy, .1, .42, .025, M['cromo'], 10)
for k in range(5):
    a = k * 2 * math.pi / 5 + .3; ex, ey = chx + math.cos(a) * .3, chy + math.sin(a) * .3
    tube('cad_pe%d' % k, (chx, chy, .1), (ex, ey, .07), .018, M['preto'], 6)
    sphere('cad_rodizio%d' % k, (ex, ey, .035), .03, M['preto'], 8)
box('cad_assento', chx - .25, chx + .25, chy - .24, chy + .22, .42, .52, M['couro'], bevel=.035)
box('cad_encosto', chx - .24, chx + .24, chy - .33, chy - .23, .56, 1.08, M['couro'], bevel=.04, rot=(math.radians(-8), 0, 0), piv=(chx, chy - .28, .56))
tube('cad_suporte', (chx, chy - .2, .45), (chx, chy - .3, .6), .02, M['cromo'], 8)
for s in (-1, 1):
    tube('cad_braco_v%d' % s, (chx + s * .27, chy - .05, .48), (chx + s * .27, chy - .05, .66), .015, M['cromo'], 8)
    box('cad_braco%d' % s, chx + s * .27 - .035, chx + s * .27 + .035, chy - .2, chy + .14, .66, .7, M['preto'], bevel=.012)

# ---------------------------------------------------------------- cadeira de visita (dobrável de metal, de lado para a mesa)
vx, vy, va = 1.2, .55, math.radians(-110)
def vrot(p): x, y, z = p; c, s = math.cos(va), math.sin(va); return (vx + x * c - y * s, vy + x * s + y * c, z)
for s in (-1, 1):
    tube('vis_pe_a%d' % s, vrot((s * .2, -.2, 0)), vrot((s * .2, .2, .9)), .011, M['aco_cinza'], 8)
    tube('vis_pe_b%d' % s, vrot((s * .2, .2, 0)), vrot((s * .2, -.15, .45)), .011, M['aco_cinza'], 8)
me_pts = [vrot(p) for p in ((-.21, -.2, .45), (.21, -.2, .45), (.21, .2, .45), (-.21, .2, .45))]
box('vis_assento', -.21, .21, -.2, .2, .44, .47, mat('assento_vis', lin('#7d5b3c'), .5), rot=(0, 0, va), piv=(0, 0, 0))
ob = bpy.data.objects['vis_assento']
for v in ob.data.vertices: v.co = Vector((v.co.x + vx, v.co.y + vy, v.co.z))
box('vis_encosto', -.2, .2, .17, .2, .72, .9, mat('assento_vis', lin('#7d5b3c'), .5), rot=(0, 0, va), piv=(0, 0, 0))
ob = bpy.data.objects['vis_encosto']
for v in ob.data.vertices: v.co = Vector((v.co.x + vx, v.co.y + vy, v.co.z))

# ---------------------------------------------------------------- lixeira
cyl('lixeira', 1.0, 1.22, 0, .32, .13, M['aco_cinza'], 20, r2=.15, cap=False)
cyl('lixeira_fundo', 1.0, 1.22, 0, .004, .13, M['aco_cinza'], 20)
for i in range(3): sphere('papel_amassado%d' % i, (.97 + i * .04, 1.2 + (i % 2) * .05, .3), .045, M['papel'], 8, (1, .9, .8))

# ---------------------------------------------------------------- quadro de investigação (parede norte)
QW, QH, QX, QZ = 2.4, 1.2, -.15, 1.62
box('quadro_fundo', QX - QW / 2, QX + QW / 2, Y1 - .03, Y1 - .004, QZ - QH / 2, QZ + QH / 2, mat('cortica', lin('#a57847'), .9))
quad('quadro_cortica', (QX, Y1 - .0335, QZ), (1, 0, 0), (0, 0, 1), QW, QH, DECALS['quadro'])
fw = .045
for nm, a in (('qm_b', (QX - QW / 2 - fw, QX + QW / 2 + fw, QZ - QH / 2 - fw, QZ - QH / 2)), ('qm_t', (QX - QW / 2 - fw, QX + QW / 2 + fw, QZ + QH / 2, QZ + QH / 2 + fw)),
              ('qm_l', (QX - QW / 2 - fw, QX - QW / 2, QZ - QH / 2, QZ + QH / 2)), ('qm_r', (QX + QW / 2, QX + QW / 2 + fw, QZ - QH / 2, QZ + QH / 2))):
    box(nm, a[0], a[1], Y1 - .05, Y1 - .005, a[2], a[3], M['madeira'], bevel=.006)
box('quadro_canaleta', QX - .5, QX + .5, Y1 - .09, Y1 - .006, QZ - QH / 2 - fw - .03, QZ - QH / 2 - fw, M['madeira'])
for i, c in enumerate(('#c0392b', '#1f3a93', '#222222')): cyl('marcador%d' % i, QX - .3 + i * .12, Y1 - .05, QZ - QH / 2 - fw, QZ - QH / 2 - fw + .018, .009, mat('marc%d' % i, lin(c), .4), 8, axis='z')

# relógio de parede (parede norte, à direita do quadro)
RX, RZ = 1.72, 2.2
me = bpy.data.meshes.new('relogio_aro'); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=.175, radius2=.175, depth=.045)
for v in bm.verts: v.co = Vector((RX + v.co.x, Y1 - .006 - .0225 + v.co.z, RZ + v.co.y))
bm.to_mesh(me); bm.free(); me.materials.append(M['madeira']); link(bpy.data.objects.new('relogio_aro', me), 'moveis')
quad('relogio_mostrador', (RX, Y1 - .055, RZ), (1, 0, 0), (0, 0, 1), .3, .3, DECALS['relogio'])

# ---------------------------------------------------------------- arquivo de aço (parede oeste, gavetas para o leste), com segredo de 4 dígitos
AX0, AX1, AY0, AY1, AH = X0 + .01, X0 + .63, -.78, -.3, 1.33
box('arq_corpo', AX0, AX1 - .02, AY0, AY1, .03, AH, M['aco_cinza'], bevel=.005)
box('arq_base', AX0 + .02, AX1 - .04, AY0 + .02, AY1 - .02, 0, .03, M['preto'])
GZ = [(.05, .35), (.37, .67), (.69, .99), (1.01, 1.31)]
for k, (z0, z1) in enumerate(GZ):
    g = 'dyn_gaveta' if k == 3 else 'moveis'
    box('arq_frente%d' % k, AX1 - .02, AX1, AY0 + .015, AY1 - .015, z0, z1, M['aco_cinza'], g, bevel=.004)
    box('arq_puxador%d' % k, AX1, AX1 + .022, (AY0 + AY1) / 2 - .07, (AY0 + AY1) / 2 + .07, z1 - .12, z1 - .1, M['cromo'], g)
    box('arq_etiqueta%d' % k, AX1, AX1 + .004, (AY0 + AY1) / 2 - .045, (AY0 + AY1) / 2 + .045, z1 - .085, z1 - .055, M['papel'], g)
    if k == 3:  # corpo da gaveta (aparece ao abrir) e o envelope dentro
        box('arq_gav_corpo_l', AX1 - .5, AX1 - .02, AY0 + .03, AY0 + .04, z0 + .03, z1 - .04, M['aco_cinza'], g)
        box('arq_gav_corpo_r', AX1 - .5, AX1 - .02, AY1 - .04, AY1 - .03, z0 + .03, z1 - .04, M['aco_cinza'], g)
        box('arq_gav_corpo_f', AX1 - .5, AX1 - .02, AY0 + .03, AY1 - .03, z0 + .03, z0 + .04, M['aco_cinza'], g)
        box('arq_gav_envelope', AX1 - .4, AX1 - .1, AY0 + .07, AY1 - .07, z0 + .04, z0 + .05, M['papel_pardo'], g)
        for i in range(5): box('arq_gav_pasta%d' % i, AX1 - .46 + i * .07, AX1 - .45 + i * .07, AY0 + .05, AY1 - .05, z0 + .04, z1 - .07, M['papel_pardo'] if i % 2 else mat('pasta_azul', lin('#3d5a80'), .7), g)
# fechadura de segredo (4 rodas numeradas) no topo da frente
LK = (AX1 + .012, (AY0 + AY1) / 2, AH - .06)
box('arq_cadeado', AX1, AX1 + .02, LK[1] - .055, LK[1] + .055, LK[2] - .025, LK[2] + .025, M['preto'], 'dyn_gaveta')
for i in range(4): cylx('arq_roda%d' % i, AX1 + .016, AX1 + .028, LK[1] - .039 + i * .026, LK[2], .011, M['latao'], 12, 'dyn_gaveta')
for i in range(4):  # o envelope fica dentro: sem tampa, mas a gaveta fechada esconde
    pass
# coisas em cima do arquivo
box('arq_caixa', AX0 + .06, AX0 + .5, AY0 + .04, AY1 - .04, AH, AH + .25, M['caixa'], bevel=.004)
quad('arq_caixa_etq', (AX0 + .5 + .002, (AY0 + AY1) / 2, AH + .13), (0, 1, 0), (0, 0, 1), .16, .08, M['papel'], 'moveis')

# ---------------------------------------------------------------- estante de livros (parede oeste, canto sudoeste)
EX0, EX1, EY0, EY1, EH = X0 + .005, X0 + .36, -2.1, -1.0, 2.05
box('est_lado_s', EX0, EX1, EY0, EY0 + .022, 0, EH, M['madeira'])
box('est_lado_n', EX0, EX1, EY1 - .022, EY1, 0, EH, M['madeira'])
box('est_topo', EX0, EX1 + .01, EY0 - .01, EY1 + .01, EH, EH + .025, M['madeira'], bevel=.004)
box('est_fundo', EX0, EX0 + .012, EY0 + .022, EY1 - .022, 0, EH, M['madeira_clara'])
box('est_rodape', EX1 - .03, EX1, EY0 + .022, EY1 - .022, 0, .08, M['madeira'])
SZ = [.08, .46, .84, 1.22, 1.6]
LISTA = None
for k, z in enumerate(SZ):
    box('est_prat%d' % k, EX0 + .012, EX1, EY0 + .022, EY1 - .022, z, z + .022, M['madeira'])
    y = EY0 + .03; zz = z + .022; Rr = __import__('random').Random(k * 7 + 1)
    while y < EY1 - .06:
        kind = Rr.random()
        if k == 2 and LISTA is None and y > EY0 + .4:  # lista telefônica amarela, grossa, deitada um pouco para fora
            LISTA = (EX1 - .14, y + .05, zz + .17)
            box('lista_tel', EX1 - .26, EX1 - .02, y, y + .09, zz, zz + .3, M['lista'], bevel=.004)
            box('lista_tel_lombada', EX1 - .021, EX1 - .018, y + .015, y + .075, zz + .03, zz + .27, mat('lista_txt', lin('#2a2a2a'), .6))
            y += .1; continue
        if kind < .18 and k > 0:  # pilha deitada
            for j in range(Rr.randint(2, 4)): box('livro_d%d_%d_%d' % (k, int(y * 100), j), EX1 - .28, EX1 - .04, y, y + .19, zz + j * .035, zz + j * .035 + .033, M['lombadas'] if j % 2 else M['madeira_clara'])
            y += .22; continue
        if kind < .32 and k < 2:  # pasta de arquivo (lombada com etiqueta)
            for j in range(Rr.randint(3, 5)):
                if y > EY1 - .1: break
                box('fichario%d_%d' % (k, int(y * 1000)), EX1 - .3, EX1 - .02, y, y + .07, zz, zz + .32, M['pastas']); y += .072
            continue
        th = Rr.uniform(.025, .05); hh = Rr.uniform(.2, .3); dd = Rr.uniform(.17, .24)
        lean = 0 if Rr.random() < .85 else math.radians(Rr.uniform(-12, 12))
        b = box('livro%d_%d' % (k, int(y * 1000)), EX1 - dd - .02, EX1 - .02, y, y + th, zz, zz + hh, M['lombadas'], rot=(lean, 0, 0), piv=(EX1, y, zz))
        # UV da lombada: pedaço aleatório do atlas de lombadas
        me = b.data; uv = me.uv_layers.new(name='UVMap'); u0, v0 = Rr.random() * .9, Rr.random() * .75
        for i, l in enumerate(me.loops):
            co = me.vertices[l.vertex_index].co
            uv.data[i].uv = (u0 + (co.y - y) / th * .04, v0 + (co.z - zz) / hh * .24)
        y += th + .002
    # pastas de arquivo também ganham UV
for ob in [o for o in sc.objects if o.name.startswith('fichario')]:
    me = ob.data; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); u0 = (hash(ob.name) % 8) / 8
    ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]; ymn, zmn = min(ys), min(zs)
    for i, l in enumerate(me.loops):
        co = me.vertices[l.vertex_index].co; uv.data[i].uv = (u0 + (co.y - ymn) / .07 * .12, (co.z - zmn) / .32 * .95)
for ob in [o for o in sc.objects if o.name.startswith('livro_d')]:
    me = ob.data; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.loops): uv.data[i].uv = (.3 + me.vertices[l.vertex_index].co.y * .02 % .5, .1 + me.vertices[l.vertex_index].co.z * .3 % .5)
# caixas de arquivo morto na prateleira de cima
for i in range(3): box('caixa_morto%d' % i, EX1 - .32, EX1 - .02, EY0 + .05 + i * .33, EY0 + .35 + i * .33, SZ[4] + .022, SZ[4] + .27, M['caixa'], bevel=.004)

# ---------------------------------------------------------------- aparador baixo (parede leste, de tijolo) com cafeteira, jornal e planta pequena
CX0, CX1, CY0, CY1, CH = X1 - .46, X1 - .01, -.35, 1.15, .78
box('apar_corpo', CX0, CX1, CY0, CY1, .06, CH - .03, M['madeira'], bevel=.004)
box('apar_tampo', CX0 - .015, CX1, CY0 - .015, CY1 + .015, CH - .03, CH, M['madeira'], bevel=.006)
box('apar_base', CX0 + .03, CX1, CY0 + .03, CY1 - .03, 0, .06, M['preto'])
for k in range(3):
    y0 = CY0 + .02 + k * .5; box('apar_porta%d' % k, CX0 - .008, CX0, y0, y0 + .46, .1, CH - .07, M['madeira_clara'], bevel=.003)
    box('apar_puxador%d' % k, CX0 - .025, CX0 - .008, y0 + .21, y0 + .25, CH - .2, CH - .12, M['latao'])
# cafeteira elétrica
cfx, cfy = X1 - .25, -.05
box('cafeteira_base', cfx - .1, cfx + .1, cfy - .1, cfy + .1, CH, CH + .03, M['preto'], bevel=.005)
box('cafeteira_torre', cfx - .1, cfx + .1, cfy + .04, cfy + .1, CH + .03, CH + .32, M['preto'], bevel=.005)
box('cafeteira_topo', cfx - .1, cfx + .1, cfy - .08, cfy + .1, CH + .26, CH + .32, M['preto'], bevel=.005)
cyl('jarra', cfx, cfy - .02, CH + .03, CH + .2, .065, mat('jarra', lin('#2b1a10'), .1), 16)
cyl('jarra_tampa', cfx, cfy - .02, CH + .2, CH + .23, .055, M['preto'], 16)
for i in range(3): cyl('xicara%d' % i, cfx - .02 + i * .0, cfy + .25 + i * .09, CH, CH + .06, .035, M['caneca'], 12)
# jornal dobrado (interativo)
quad('jornal', (X1 - .24, .72, CH + .0125), (0, 1, 0), (-1, 0, 0), .3, .3, DECALS['jornal'])
box('jornal_base', X1 - .39, X1 - .09, .57, .87, CH, CH + .01, M['papel'])
# planta
cyl('vaso_p', X1 - .23, 1.0, CH, CH + .14, .06, M['vaso'], 16, r2=.075)
for i in range(14):
    leaf('folha_p%d' % i, (X1 - .23, 1.0, CH + .13), i * 2.4, RG.uniform(.3, 1.2), RG.uniform(.12, .2), .045, M['folha'] if i % 3 else folha2)

# mapa emoldurado acima do aparador
MPZ, MPY = 1.55, .4
box('mapa_moldura', X1 - .035, X1 - .005, MPY - .48, MPY + .48, MPZ - .37, MPZ + .37, M['madeira'], bevel=.005)
quad('mapa', (X1 - .0375, MPY, MPZ), (0, -1, 0), (0, 0, 1), .88, .66, DECALS['mapa'])

# ---------------------------------------------------------------- cabideiro com chapéu e capa (canto nordeste)
hx, hy = 2.12, 1.95
for k in range(4):
    a = k * math.pi / 2 + .4; tube('cab_pe%d' % k, (hx, hy, .12), (hx + math.cos(a) * .25, hy + math.sin(a) * .25, .01), .014, M['madeira'], 8)
cyl('cab_haste', hx, hy, .05, 1.8, .018, M['madeira'], 10)
sphere('cab_topo', (hx, hy, 1.81), .03, M['madeira'], 10)
for k in range(4):
    a = k * math.pi / 2; tube('cab_gancho%d' % k, (hx, hy, 1.7), (hx + math.cos(a) * .13, hy + math.sin(a) * .13, 1.76), .009, M['madeira'], 6)
# chapéu fedora no gancho de cima
cyl('chapeu_aba', hx + .11, hy, 1.74, 1.755, .15, M['feltro'], 24)
cyl('chapeu_copa', hx + .11, hy, 1.755, 1.87, .085, M['feltro'], 20, r2=.075)
cyl('chapeu_fita', hx + .11, hy, 1.755, 1.785, .087, mat('fita', lin('#1a1512'), .6), 20)
# capa de chuva pendurada
prof = [(1.70, .05), (1.66, .12), (1.6, .19), (1.45, .2), (1.2, .19), (1.0, .21), (.78, .24)]  # (altura, raio)
me = bpy.data.meshes.new('capa'); bm = bmesh.new(); seg = 16; rings = []
for z, r in prof: rings.append([bm.verts.new((hx - .02 + math.cos(2 * math.pi * k / seg) * r * .55, hy - .16 + math.sin(2 * math.pi * k / seg) * r, z)) for k in range(seg)])
for a_, b_ in zip(rings, rings[1:]):
    for k in range(seg): bm.faces.new([a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]])
bm.faces.new(rings[0]); bm.to_mesh(me); bm.free(); me.materials.append(M['tecido']); link(bpy.data.objects.new('capa', me), 'moveis')
for s_ in (-1, 1): tube('capa_manga%d' % s_, (hx - .02, hy - .16 + s_ * .19, 1.58), (hx - .0, hy - .16 + s_ * .21, 1.0), .045, M['tecido'], 10)
tube('capa_cinto', (hx - .02 - .133, hy - .16 - .2, 1.2), (hx - .02 - .133, hy - .16 + .2, 1.2), .012, M['tecido'], 6)
box('capa_gola', hx - .1, hx + .06, hy - .24, hy - .08, 1.64, 1.72, M['tecido'], rot=(0, 0, 0))

# ---------------------------------------------------------------- planta grande (canto noroeste, ao lado da janela)
cyl('vaso_g', -2.15, 2.0, 0, .36, .16, M['vaso'], 20, r2=.2)
cyl('terra_g', -2.15, 2.0, .33, .345, .185, M['terra'], 20)
for st in range(3):  # três troncos de dracena
    sx, sy = -2.15 + (st - 1) * .05, 2.0 + (st % 2) * .04; top = .95 + st * .35
    tube('tronco_g%d' % st, (sx, sy, .34), (sx + (st - 1) * .06, sy - .03, top), .018, M['madeira'], 8)
    for i in range(16):
        a = RG.uniform(0, 2 * math.pi); t = RG.uniform(-.2, .9)
        leaf('folha_g%d_%d' % (st, i), (sx + (st - 1) * .06, sy - .03, top - RG.uniform(0, .12)), a, t, RG.uniform(.28, .42), RG.uniform(.05, .07), M['folha'] if i % 3 else folha2)

# ---------------------------------------------------------------- porta (fechada) na parede sul, com vidro jateado e letreiro
DXc, DW, DH = DOOR['x'], DOOR['w'], DOOR['h']
for nm, a in (('bat_l', (DXc - DW / 2 - .07, DXc - DW / 2)), ('bat_r', (DXc + DW / 2, DXc + DW / 2 + .07))):
    box(nm, a[0], a[1], Y0, Y0 + .025, 0, DH + .07, M['madeira'], bevel=.004)
box('bat_t', DXc - DW / 2 - .07, DXc + DW / 2 + .07, Y0, Y0 + .025, DH, DH + .07, M['madeira'], bevel=.004)
box('porta_folha', DXc - DW / 2 + .004, DXc + DW / 2 - .004, Y0 + .005, Y0 + .045, 0, DH - .004, M['madeira'])
for nm, a in (('pt_b', (DXc - DW / 2 + .1, DXc + DW / 2 - .1, 1.1, 1.17)), ('pt_t', (DXc - DW / 2 + .1, DXc + DW / 2 - .1, 1.93, 2.0)),
              ('pt_l', (DXc - DW / 2 + .1, DXc - DW / 2 + .17, 1.17, 1.93)), ('pt_r', (DXc + DW / 2 - .17, DXc + DW / 2 - .1, 1.17, 1.93))):
    box(nm, a[0], a[1], Y0 + .045, Y0 + .055, a[2], a[3], M['madeira_clara'])
quad('porta_vidro', (DXc, Y0 + .049, 1.55), (-1, 0, 0), (0, 0, 1), DW - .34, .76, DECALS['porta_vidro'])
for nm, z in (('pt_almofada', (.25, .95)),):
    box(nm, DXc - DW / 2 + .12, DXc + DW / 2 - .12, Y0 + .045, Y0 + .052, z[0], z[1], M['madeira_clara'])
box('macaneta_esp', DXc - DW / 2 + .06, DXc - DW / 2 + .1, Y0 + .045, Y0 + .055, .93, 1.12, M['latao'])
tube('macaneta', (DXc - DW / 2 + .08, Y0 + .055, 1.0), (DXc - DW / 2 + .08, Y0 + .1, 1.0), .012, M['latao'], 8)
tube('macaneta_b', (DXc - DW / 2 + .08, Y0 + .1, 1.0), (DXc - DW / 2 + .19, Y0 + .1, 1.0), .011, M['latao'], 8)

# calendário na parede sul
box('cal_base', .22, .58, Y0, Y0 + .006, 1.12, 1.82, M['papel'])
quad('calendario', (.4, Y0 + .0085, 1.47), (-1, 0, 0), (0, 0, 1), .34, .68, DECALS['calendario'])
tube('cal_prego', (.4, Y0, 1.86), (.4, Y0 + .02, 1.86), .003, M['cromo'], 6)

# interruptor ao lado da porta
box('interruptor', DXc + DW / 2 + .14, DXc + DW / 2 + .22, Y0, Y0 + .012, 1.05, 1.17, M['bege'])

# ---------------------------------------------------------------- luminárias fluorescentes de embutir (forro) e ar-condicionado de janela? (não: limpo)
for k, ly0 in enumerate((-1.05, .95)):
    box('lum_caixa%d' % k, -.65, .65, ly0 - .17, ly0 + .17, H - .03, H - .001, M['aco_cinza'])
    box('lum_difusor%d' % k, -.6, .6, ly0 - .13, ly0 + .13, H - .036, H - .03, M['luminaria'])

# ---------------------------------------------------------------- luzes (só para o bake)
def area(name, loc, size, power, col, rot=(0, 0, 0), shape='RECTANGLE', sy=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = col; ld.shape = shape; ld.size = size
    if sy: ld.size_y = sy
    ob = bpy.data.objects.new(name, ld); ob.location = loc; ob.rotation_euler = rot; sc.collection.objects.link(ob); return ob
for k, ly0 in enumerate((-1.05, .95)):
    area('fluor%d' % k, (0, ly0, H - .04), 1.2, 260, (1, .96, .9), shape='RECTANGLE', sy=.26)
# céu entrando pela janela (luz difusa grande no vão) + sol da tarde em faixas pela persiana
area('janela_luz', (X0 - .3, (WIN['y0'] + WIN['y1']) / 2, (WIN['z0'] + WIN['z1']) / 2), 1.5, 90, (.86, .92, 1.0), rot=(0, math.radians(-90), 0), sy=1.15)  # emite para dentro da sala (+x)
sun = bpy.data.lights.new('sol', 'SUN'); sun.energy = 4.2; sun.color = (1, .9, .76); sun.angle = math.radians(1.5)
so = bpy.data.objects.new('sol', sun); so.rotation_euler = Euler((math.radians(52), 0, math.radians(-62)), 'XYZ'); sc.collection.objects.link(so)
pl = bpy.data.lights.new('abajur_luz', 'POINT'); pl.energy = 14; pl.color = (1, .8, .55); pl.shadow_soft_size = .02
po = bpy.data.objects.new('abajur_luz', pl); po.location = (lx - .12, ly - .04, DZ + .3); sc.collection.objects.link(po)
# mundo: um pouco de luz ambiente (o lado de fora é claro)
wo = bpy.data.worlds.new('mundo'); sc.world = wo; wo.use_nodes = True
wo.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .9, 1); wo.node_tree.nodes['Background'].inputs[1].default_value = .35

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4

# ---------------------------------------------------------------- dados para o jogo: colisão e pontos de interação
OBST = [
    [DX0 - .02, DX1 + .02, DY0 - .02, DY1 + .02],   # mesa
    [chx - .3, chx + .3, chy - .38, chy + .28],       # cadeira do detetive
    [vx - .27, vx + .27, vy - .27, vy + .27],         # cadeira de visita
    [AX0, AX1 + .03, AY0, AY1],                       # arquivo
    [EX0, EX1, EY0, EY1],                             # estante
    [CX0 - .03, X1, CY0 - .02, CY1 + .02],            # aparador
    [hx - .28, X1, hy - .28, Y1],                     # cabideiro
    [-2.5, -1.92, 1.78, 2.3],                         # planta
    [.86, 1.14, 1.08, 1.36],                          # lixeira
]
TARGETS = {
    'computador': [cx, fy, scz], 'telefone': [px, py, DZ + .07], 'secretaria': [ax, ay, DZ + .04],
    'pasta': [.2, .82, DZ + .02], 'agenda': [.2, 1.16, DZ + .03], 'quadro': [QX, Y1 - .04, QZ],
    'arquivo': [AX1 + .02, (AY0 + AY1) / 2, AH - .1], 'lista': list(LISTA), 'jornal': [X1 - .24, .72, CH + .02],
    'porta': [DXc, Y0 + .05, 1.2], 'calendario': [.4, Y0 + .01, 1.47], 'mapa': [X1 - .04, MPY, MPZ], 'janela': [X0 - .05, (WIN['y0'] + WIN['y1']) / 2, 1.55],
}
DYN = {'gaveta': {'axis': [1, 0, 0], 'open': .42}}
