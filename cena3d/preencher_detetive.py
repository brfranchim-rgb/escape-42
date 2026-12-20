# Escape 42 · Sala do detetive: roda o preencher.py (sobras dos atlas com a cor das bordas) e trata o atlas
# dos móveis, que aqui fica dividido em várias malhas (cor_o_0.bin, cor_o_1.bin...).
# Uso: blender -b -P preencher_detetive.py -- <pasta cena-detetive>   (ou python com o bpy do pip)
import os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'preencher.py'); G = {'__name__': '__main__', '__file__': SRC}
exec(compile(open(SRC, encoding='utf-8').read(), SRC, 'exec'), G)  # trata luz_o e cor_gaveta (malha com o mesmo nome)
DIR = G['DIR']
for f in sorted(os.listdir(DIR)):
    if f.startswith('cor_') and f.endswith('.jpg') and not os.path.exists(os.path.join(DIR, f[:-4] + '.bin')):
        bins = sorted(b for b in os.listdir(DIR) if b.startswith(f[:-4] + '_') and b.endswith('.bin'))
        if bins: G['run'](f, bins)
