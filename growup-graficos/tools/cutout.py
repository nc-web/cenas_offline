"""Recorta pessoas/logos do fundo com rembg (isnet-general-use) e grava PNG com transparência.

Uso:  python3 tools/cutout.py imagem.jpg saida.png [x0 y0 x1 y1]
      (a caixa opcional, em píxeis do original, recorta só essa zona — melhor para logos)

Também grava saida_prev.jpg sobre verde para verificar o recorte.
Notas:
 - Funciona muito bem em pessoas e no logo Grow uP (vermelho/branco).
 - Pode deixar "fantasmas" de baixa opacidade: limpa com np.clip((a-0.3)/0.5,0,1).
 - Usa a máscara em resolução original e redimensiona-a para a versão ampliada (EDSR).
"""
import sys
from PIL import Image
from rembg import remove, new_session

im = Image.open(sys.argv[1]).convert('RGB')
if len(sys.argv) == 7:
    im = im.crop(tuple(int(v) for v in sys.argv[3:7]))
out = remove(im, session=new_session('isnet-general-use'))
out.save(sys.argv[2])
bg = Image.new('RGBA', out.size, (0, 200, 0, 255)); bg.alpha_composite(out)
bg.convert('RGB').save(sys.argv[2].rsplit('.', 1)[0] + '_prev.jpg')
print(out.size)
