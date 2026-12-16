# Créditos das imagens 360° (versão /realista)

As imagens são renders da cena 3D da ala cirúrgica em `cena3d/hospital.py`, feitos no Blender (Cycles) a partir de cada ponto do jogo.

## Planta

1. O jogo começa na sala de preparo (p1).
2. A porta da sala de preparo dá na sala de cirurgia (s1, s1a, s1b, s1c).
3. Na parede oposta da sala de cirurgia fica a porta dupla principal, que tem o painel de senha 042.
4. A porta principal leva ao corredor (k1, k2, k3).
5. O cofre e a prancheta com a senha 739 ficam na parede direita (leste) da sala de cirurgia.

Os pontos de mira de cada ponto (u/v) estão em `cena3d/render/pontos.json`.

## Materiais (licença CC0, Poly Haven)

Os itens de licença **CC0** (domínio público) podem ser usados para qualquer fim, inclusive comercial, sem autorização e sem crédito. O crédito abaixo é só cortesia.

- **Texturas:**
  - plaster_grey_04: reboco das paredes.
  - granite_tile_03: piso das salas.
  - interior_tiles: piso do corredor.
- **Modelos:**
  - wheelchair_01
  - plastic_monobloc_chair_01
  - metal_trash_can
  - wall_clock
  - steel_frame_shelves_01
  - metal_stool_01
  - clipboard
  - medical_box
  - drawer_cabinet

O restante foi modelado no próprio script: mesa cirúrgica, foco, aparelho de anestesia, armários, cofre, portas e placas.

Licença: https://polyhaven.com/license

## Arquivos

Cada ponto tem duas versões:

- `-d`: escura, sem lanterna.
- `-l`: iluminada pela lanterna.

Cada versão vem em dois tamanhos:

- `2k`: 2048×1024, usado nas TVs.
- `4k`: 4096×2048, usado no PC.

Para gerar de novo:

```
blender -b -P cena3d/hospital.py -- cena3d/render 4096 32 all
blender -b -P cena3d/gerar_panos.py -- cena3d/render pano-real
```
