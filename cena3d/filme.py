# Escape 42 · filme interativo: renderiza os vídeos curtos de cada escolha no hospital do Blender (hospital.py).
# Cada vídeo termina exatamente no quadro em que o próximo começa, então a TV emenda sem corte.
# uso: blender -b -P filme.py -- <saida> [largura=1280] [clipes=all] [--test] [--cycles amostras]
#   --test: só um quadro do meio e o último de cada clipe (para conferir enquadramento e tempo de render)
import bpy, sys, os, math, time

ROOT = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(ROOT, '..', 'filme')
WIDTH = int(argv[1]) if len(argv) > 1 else 1280
ONLY = argv[2].split(',') if len(argv) > 2 and argv[2] not in ('all', '') else None
TEST = '--test' in argv
CYC = int(argv[argv.index('--cycles') + 1]) if '--cycles' in argv else 0
SAMP = int(argv[argv.index('--s') + 1]) if '--s' in argv else 16
NORT = '--nort' in argv
AT = [float(x) for x in argv[argv.index('--at') + 1].split(',')] if '--at' in argv else None
FPS = 24
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- monta o hospital (sem renderizar nada)
HOSP = os.path.join(ROOT, 'hospital.py')
sys.argv = [sys.argv[0], '--', os.path.join(ROOT, 'render_tmp'), '64', '1', '__nenhum__']
HG = {'__name__': '__main__', '__file__': HOSP}
exec(compile(open(HOSP, encoding='utf-8').read(), HOSP, 'exec'), HG)
sc = bpy.context.scene
S, M, box, cyl, cut = HG['S'], HG['M'], HG['box'], HG['cyl'], HG['cut']
SX = S['x1']
for ob in list(sc.objects):
    if ob.type == 'CAMERA': bpy.data.objects.remove(ob)

# ---------------------------------------------------------------- cofre por dentro (oco, com o antídoto)
corpo = bpy.data.objects['cofre_corpo']
cut(corpo, box('cofre_oco', SX - .43, SX - .05, .03, .47, 1.03, 1.52, None))
vial_m = HG['flat']('antidoto', (.2, .9, .45), .15, emit=(.25, 1., .5), estr=4.)
cyl('antidoto', SX - .24, .3, 1.03, 1.14, .022, vial_m, 24)
cyl('antidoto_tampa', SX - .24, .3, 1.14, 1.16, .024, M['whiteP'], 24)
box('cofre_envelope', SX - .3, SX - .12, .08, .2, 1.03, 1.036, M['cream'])
pl = bpy.data.lights.new('luz_cofre', 'POINT'); pl.energy = .35; pl.color = (.4, 1., .6); pl.shadow_soft_size = .03
o = bpy.data.objects.new('luz_cofre', pl); o.location = (SX - .2, .3, 1.3); sc.collection.objects.link(o)

# ---------------------------------------------------------------- dobradiças: cada porta gira num pivô
def pivot(name, loc, parts):
    p = bpy.data.objects.new(name, None); p.location = loc; sc.collection.objects.link(p)
    bpy.context.view_layer.update()
    for ob in parts:
        mw = ob.matrix_world.copy(); ob.parent = p; ob.matrix_parent_inverse = p.matrix_world.inverted(); ob.matrix_world = mw
    print('PIVO', name, len(parts))
    return p
obs = [o for o in sc.objects if o.type == 'MESH']
def near(o, x0, x1, y0, y1):
    bpy.context.view_layer.update()
    c = o.matrix_world @ (sum((v.co for v in o.data.vertices), o.data.vertices[0].co * 0) / max(1, len(o.data.vertices)))
    return x0 < c.x < x1 and y0 < c.y < y1
P_PREP = pivot('piv_preparo', (-.47, -3.1, 0), [o for o in obs if o.name.startswith('porta_preparo') or (o.name.startswith('maca') and near(o, -.6, .6, -3.3, -2.9))])
P_COFRE = pivot('piv_cofre', (SX - .43, 0, 0), [o for o in obs if o.name.startswith('cofre_') and o.name not in ('cofre_corpo', 'cofre_oco', 'cofre_envelope')])
P_MAIN_E = pivot('piv_main_e', (-.81, 3.3, 0), [o for o in obs if o.name.startswith('porta_main_e') or o.name.startswith('borracha_meio') or (o.name.startswith('placa_emp') and near(o, -.9, 0, 3.2, 3.4))])
P_MAIN_D = pivot('piv_main_d', (.81, 3.3, 0), [o for o in obs if o.name.startswith('porta_main_d') or (o.name.startswith('placa_emp') and near(o, 0, .9, 3.2, 3.4))])

# LEDs com material próprio (o do cofre e o do painel piscam/mudam de cor separados)
def own_led(name):
    ob = bpy.data.objects[name]; m = ob.material_slots[0].material.copy(); m.name = name + '_m'; ob.material_slots[0].material = m
    return m.node_tree.nodes['Principled BSDF']
LED_C, LED_P = own_led('cofre_led'), own_led('painel_led')
CORR_LIGHTS = [o.data for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'AREA' and o.location.y > 4]

# ---------------------------------------------------------------- câmera olhando para um alvo que anda
cd = bpy.data.cameras.new('cam'); cd.lens = 24; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 60
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('alvo', None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

# ---------------------------------------------------------------- render: EEVEE (estável quadro a quadro, sem chuvisco de denoise)
if CYC:
    sc.render.engine = 'CYCLES'; sc.cycles.samples = CYC
else:
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: sc.render.engine = eng; break
        except Exception: pass
    ee = sc.eevee
    for k, v in (('taa_render_samples', SAMP), ('use_raytracing', not NORT), ('use_shadows', True), ('shadow_ray_count', 2), ('shadow_step_count', 8),
                 ('use_gtao', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION'), ('use_fast_gi', True), ('gi_diffuse_bounces', 2)):
        try: setattr(ee, k, v)
        except Exception as e: print('EEVEE?', k, e)
    try:
        ee.ray_tracing_method = 'SCREEN'; ee.ray_tracing_options.resolution_scale = '2'; ee.ray_tracing_options.use_denoise = True
    except Exception as e: print('RT?', e)
    for l in [o.data for o in sc.objects if o.type == 'LIGHT']:
        try: l.use_shadow = True; l.shadow_jitter = False
        except Exception: pass
sc.render.resolution_x = WIDTH; sc.render.resolution_y = WIDTH * 9 // 16; sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.6
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'; sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False

# ---------------------------------------------------------------- poses (posição do olho, ponto olhado)
A = ((.8, -1.7, 1.6), (3.2, -.15, 1.3))          # sala de cirurgia, olhando a parede do cofre
K = ((2.05, .2, 1.5), (2.76, .3, 1.3))            # de frente para o teclado do cofre
PP = ((2.5, -.49, 1.45), (3.18, -.49, 1.41))      # lendo a prancheta
PP2 = ((2.56, -.49, 1.45), (3.18, -.49, 1.41))
D = ((1.0, 2.45, 1.55), (1.12, 3.19, 1.33))       # painel da porta principal
TO_K = ((2.2, -.05, 1.52), (2.76, .28, 1.32))

# cada clipe: duração (s), chaves da câmera [(t, pose)], ações [(nome, t0, t1, de, para)]
CLIPS = {
    'c1': (10, [(0, ((0, -5.6, 1.6), (0, -3.1, 1.35))), (1.4, ((0, -5.4, 1.6), (0, -3.1, 1.4))), (3.6, ((0, -3.9, 1.6), (0, -1, 1.5))),
                (5.0, ((0, -2.5, 1.6), (-.3, 1, 1.5))), (6.6, ((.25, -2.0, 1.6), (-2.6, .6, 1.45))), (8.6, ((.6, -1.8, 1.6), (3.2, -.3, 1.35))), (10, A)],
           [('prep', 1.2, 3.0, 0, 95)]),
    'cA': (9, [(0, A), (2.6, ((2.0, -.75, 1.58), (3.18, -.49, 1.42))), (4.0, PP), (6.0, PP2), (7.6, TO_K), (9, K)], []),
    'cB': (5, [(0, A), (2.5, ((1.7, -.6, 1.58), (2.76, .25, 1.3))), (5, K)], []),
    'cP': (8, [(0, K), (1.8, ((2.3, -.3, 1.5), (3.18, -.49, 1.41))), (3.2, PP), (5.2, PP2), (6.6, TO_K), (8, K)], []),
    'cErrK': (3, [(0, K), (1.4, ((2.12, .22, 1.49), (2.76, .3, 1.3))), (3, K)], [('ledC_err', .2, 2.6, 0, 0)]),
    'c3': (12, [(0, K), (1.0, K), (3.6, ((2.25, .15, 1.45), (2.95, .3, 1.27))), (5.5, ((2.3, .22, 1.42), (2.95, .28, 1.25))),
                (7.5, ((1.9, 1.0, 1.58), (1.0, 3.19, 1.35))), (10, ((1.05, 2.2, 1.56), (1.1, 3.19, 1.34))), (12, D)],
           [('ledC_ok', .4, .6, 0, 1), ('cofre', 1.0, 2.8, 0, 105)]),
    'cErrD': (3, [(0, D), (1.4, ((1.03, 2.55, 1.54), (1.12, 3.19, 1.33))), (3, D)], [('ledP_err', .2, 2.6, 0, 0)]),
    'c4': (11, [(0, D), (1.0, D), (2.6, ((.4, 2.6, 1.6), (-1.2, 5.2, 1.5))), (4.6, ((0, 3.7, 1.6), (-3, 5.6, 1.5))), (6.5, ((-.2, 4.6, 1.6), (-6, 4.6, 1.45))),
                (8.5, ((-1.0, 4.55, 1.6), (-7, 4.5, 1.4))), (11, ((-2.0, 4.5, 1.6), (-7.9, 4.5, 1.35)))],
           [('ledP_ok', .4, .6, 0, 1), ('main', 1.0, 2.6, 0, 82), ('flicker', 8.0, 9.6, 0, 0)]),
}
# estado inicial de cada clipe (o que já aconteceu antes dele)
BEFORE = {'c1': {}, 'cA': {'prep': 95}, 'cB': {'prep': 95}, 'cP': {'prep': 95}, 'cErrK': {'prep': 95}, 'c3': {'prep': 95},
          'cErrD': {'prep': 95, 'cofre': 105, 'ledC': 1}, 'c4': {'prep': 95, 'cofre': 105, 'ledC': 1}}

RED, GREEN = (1, .1, .05, 1), (.15, 1, .3, 1)
def F(t): return 1 + round(t * FPS)
def key_rot(p, frame, deg): p.rotation_euler = (0, 0, math.radians(deg)); p.keyframe_insert('rotation_euler', frame=frame)
def key_led(bs, frame, col, strength):
    bs.inputs['Emission Color'].default_value = col; bs.inputs['Emission Color'].keyframe_insert('default_value', frame=frame)
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    bs.inputs['Base Color'].default_value = col; bs.inputs['Base Color'].keyframe_insert('default_value', frame=frame)
def clear_anim():
    for ob in list(sc.objects): ob.animation_data_clear()
    for m in bpy.data.materials:
        if m.node_tree: m.node_tree.animation_data_clear()
    for l in bpy.data.lights: l.animation_data_clear()

def setup(name):
    dur, keys, acts = CLIPS[name]; st = BEFORE[name]; clear_anim()
    sc.frame_start, sc.frame_end = 1, F(dur)
    for (t, (pos, look)) in keys:
        cam.location = pos; cam.keyframe_insert('location', frame=F(t)); tgt.location = look; tgt.keyframe_insert('location', frame=F(t))
    key_rot(P_PREP, 1, st.get('prep', 0)); key_rot(P_COFRE, 1, st.get('cofre', 0))
    key_rot(P_MAIN_E, 1, st.get('main', 0)); key_rot(P_MAIN_D, 1, -st.get('main', 0))
    key_led(LED_C, 1, GREEN if st.get('ledC') else RED, 6.); key_led(LED_P, 1, RED, 6.)
    base_e = {l.name: l.energy for l in CORR_LIGHTS}
    for l in CORR_LIGHTS: l.keyframe_insert('energy', frame=1)
    for (a, t0, t1, v0, v1) in acts:
        if a in ('prep', 'cofre'):
            p = P_PREP if a == 'prep' else P_COFRE; key_rot(p, F(t0), v0); key_rot(p, F(t1), v1)
        elif a == 'main':
            key_rot(P_MAIN_E, F(t0), v0); key_rot(P_MAIN_E, F(t1), v1); key_rot(P_MAIN_D, F(t0), -v0); key_rot(P_MAIN_D, F(t1), -v1)
        elif a in ('ledC_ok', 'ledP_ok'):
            bs = LED_C if a == 'ledC_ok' else LED_P; key_led(bs, F(t0), RED, 6.); key_led(bs, F(t1), GREEN, 9.)
        elif a in ('ledC_err', 'ledP_err'):
            bs = LED_C if a == 'ledC_err' else LED_P; n = 3; step = (t1 - t0) / (n * 2)
            for i in range(n * 2 + 1): key_led(bs, F(t0 + i * step), RED, 26. if i % 2 else 1.5)
            key_led(bs, F(t1) + 2, RED, 6.)
        elif a == 'flicker':
            for i, (dt, k) in enumerate(((0, 1), (.15, .25), (.3, 1), (.55, .1), (.7, .8), (.9, .2), (1.2, 1), (1.6, 1))):
                for l in CORR_LIGHTS: l.energy = base_e[l.name] * k; l.keyframe_insert('energy', frame=F(t0 + dt))
            for l in CORR_LIGHTS: l.energy = base_e[l.name]
    # as luzes piscando mudam de uma vez (sem rampa)
    for l in CORR_LIGHTS:
        if l.animation_data and l.animation_data.action:
            for fc in getattr(l.animation_data.action, 'fcurves', []):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return dur

def render_frame(frame, path):
    sc.frame_set(frame); sc.render.filepath = path; bpy.ops.render.render(write_still=True)

names = [n for n in CLIPS if not ONLY or n in ONLY]
for name in names:
    dur = setup(name); n = F(dur)
    if TEST:
        for fr, tag in ([(F(a), '%g' % a) for a in AT] if AT else ((max(1, n // 2), 'meio'), (n, 'fim'))):
            t = time.time(); render_frame(fr, os.path.join(OUT, 'teste_%s_%s.png' % (name, tag))); print('TESTE', name, tag, '%.1fs' % (time.time() - t))
        continue
    d = os.path.join(OUT, 'frames_' + name); os.makedirs(d, exist_ok=True); t0 = time.time()
    for fr in range(1, n + 1):
        p = os.path.join(d, '%04d.png' % fr)
        if os.path.exists(p): continue
        render_frame(fr, p)
    print('CLIPE', name, n, 'quadros', '%.0fs' % (time.time() - t0))
print('PRONTO')
