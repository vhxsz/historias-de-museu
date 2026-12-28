"""Mostra os planos lado a lado, para conferir o vídeo inteiro numa olhada.
uso: $M ver_planos.py <pasta> saida.jpg [p01,p02 | tudo] [--prontos] [--em .1,.5,.95] [--largura 216]
sem --prontos: desenha direto da montagem.json, antes de montar. A linha vermelha é a altura da legenda: rosto não pode ficar nela
com --prontos: tira os quadros dos planos já montados, com legenda e letreiro"""
import argparse, json, pathlib, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import montar, viva
from PIL import Image, ImageDraw


def marca(im, texto, linha=None):
    d = ImageDraw.Draw(im); d.text((4, 4), texto, fill=(255, 255, 0))
    if linha: d.line((0, linha, im.width, linha), fill=(255, 80, 80))
    return im


def antes(a):
    P, p, em, w, h = a; f = viva.Foto(P, p)
    return [marca(montar.revelar(f.quadro(u, u * 1.6 + .3), p.get('cor', 'palacio'), 3, 0, 1, p.get('nitidez', 1)).convert('RGB').resize((w, h)), f"{p['id']} {u}", int(h * .56)) for u in em]


def pronto(a):
    P, p, em, w, h = a; n = p['q1'] - p['q0']; arq = max((P / 'saida/_planos').glob(p['id'] + '-*.mov'), key=lambda x: x.stat().st_mtime); o = []
    for u in em:
        b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{int(n * min(u, .97)) / 24:.3f}', '-i', str(arq), '-frames:v', '1', '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        o.append(marca(Image.frombytes('RGB', (w, h), b[:w * h * 3]) if len(b) >= w * h * 3 else Image.new('RGB', (w, h)), p['id']))
    return o


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('pasta'); A.add_argument('saida'); A.add_argument('ids', nargs='?', default='tudo'); A.add_argument('--prontos', action='store_true'); A.add_argument('--em', default=''); A.add_argument('--largura', type=int, default=216); x = A.parse_args()
    P = pathlib.Path(x.pasta).resolve(); w = x.largura; h = w * 16 // 9; em = [float(k) for k in (x.em or ('.3,.9' if x.prontos else '.02,.55,.98')).split(',')]
    M = montar.tabela(P)[2]['planos'] if x.prontos else json.loads((P / 'montagem.json').read_text())['planos']; M = [p for p in M if x.ids == 'tudo' or p['id'] in x.ids.split(',')]
    with (ThreadPoolExecutor(6) if x.prontos else ProcessPoolExecutor(5)) as ex: R = list(ex.map(pronto if x.prontos else antes, [(P, p, em, w, h) for p in M]))
    lar = len(em) * w + 8; col = min(len(R), max(1, 2560 // lar)); g = Image.new('RGB', (col * lar, -(-len(R) // col) * (h + 8)), (40, 40, 40))
    for i, r in enumerate(R):
        for j, im in enumerate(r): g.paste(im, (i % col * lar + j * w, i // col * (h + 8)))
    g.save(x.saida, quality=88); print(g.size, len(R), 'planos')
