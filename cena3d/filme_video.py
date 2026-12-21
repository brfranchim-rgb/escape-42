# Escape 42 · junta os quadros de cada clipe (filme.py) em MP4 H.264 leve para a TV, e salva o primeiro e o último quadro em JPG.
# uso: blender -b -P filme_video.py -- <pasta com frames_*> <saida> [crf=MEDIUM]
import bpy, sys, os

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
CRF = argv[2] if len(argv) > 2 else 'MEDIUM'
os.makedirs(OUT, exist_ok=True)

def jpg(src, dst):
    im = bpy.data.images.load(src); im.file_format = 'JPEG'
    sc = bpy.data.scenes.get('jpg') or bpy.data.scenes.new('jpg')
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    try: sc.render.image_settings.media_type = 'IMAGE'
    except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
    im.save_render(dst, scene=sc); bpy.data.images.remove(im)

for d in sorted(os.listdir(SRC)):
    if not d.startswith('frames_'): continue
    name = d[7:]; fd = os.path.join(SRC, d)
    files = sorted(f for f in os.listdir(fd) if f.endswith('.png'))
    if not files: continue
    sc = bpy.data.scenes.new('v_' + name); bpy.context.window_manager  # noqa
    bpy.context.window.scene = sc if bpy.context.window else sc
    se = sc.sequence_editor_create()
    coll = se.strips if hasattr(se, 'strips') else se.sequences
    st = coll.new_image(name, os.path.join(fd, files[0]), 1, 1)
    for f in files[1:]: st.elements.append(f)
    sc.frame_start, sc.frame_end = 1, len(files)
    sc.render.fps = 24; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    ims = sc.render.image_settings
    try: ims.media_type = 'VIDEO'
    except Exception: pass
    ims.file_format = 'FFMPEG'; ims.color_mode = 'RGB'
    ff = sc.render.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = CRF; ff.ffmpeg_preset = 'GOOD'
    ff.gopsize = 24; ff.use_max_b_frames = False; ff.audio_codec = 'NONE'
    sc.render.use_sequencer = True; sc.render.use_compositing = False
    sc.render.filepath = os.path.join(OUT, name + '.mp4'); sc.render.use_file_extension = False
    bpy.ops.render.render(animation=True, scene=sc.name)
    jpg(os.path.join(fd, files[0]), os.path.join(OUT, name + '_ini.jpg'))
    jpg(os.path.join(fd, files[-1]), os.path.join(OUT, name + '_fim.jpg'))
    print('VIDEO', name, len(files), 'quadros', os.path.getsize(os.path.join(OUT, name + '.mp4')) // 1024, 'KB')
print('PRONTO')
