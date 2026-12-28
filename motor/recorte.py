"""Ferramentas para montar peças à mão a partir das pinturas (usadas pelos pecas.py dos episódios).
poligono: recorte pelo contorno · curva: contorno liso que passa pelos pontos · tom: cor, contraste e claridade · tampa: some com um pedaço e preenche com a tinta em volta, com a textura da tela
Ator: personagem em camadas que andam juntas. ator.camada('capuz', im) apara as sobras e guarda onde a camada fica; pecas.json leva isso para o montagem.py, que junta tudo com atua()."""
import json, pathlib, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); Image.MAX_IMAGE_PIXELS = None


def curva(pts, n=14, fecha=True):
    p = np.array(pts, float); q = np.concatenate([p[-1:], p, p[:2]]) if fecha else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]); o = []
    for i in range(len(p) if fecha else len(p) - 1):
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        for t in np.linspace(0, 1, n, endpoint=False): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return [tuple(x) for x in o] + ([] if fecha else [tuple(p[-1])])


def forma(tam, *poligonos, macio=1.6, k=2):
    """máscara (0 a 255) do tamanho da pintura; pontos em fração dela"""
    w, h = tam; m = Image.new('L', (w * k, h * k), 0); d = ImageDraw.Draw(m)
    for p in poligonos: d.polygon([(x * w * k, y * h * k) for x, y in p], fill=255)
    m = m.resize(tam, Image.LANCZOS); return m.filter(ImageFilter.GaussianBlur(macio)) if macio else m


def linha(tam, pts, larg, macio=1.2):
    """máscara de um traço (lança, corda); larg em fração da largura"""
    w, h = tam; m = Image.new('L', tam, 0); ImageDraw.Draw(m).line([(x * w, y * h) for x, y in pts], fill=255, width=max(1, int(larg * w)), joint='curve'); return m.filter(ImageFilter.GaussianBlur(macio))


def com(im, m): im = im.convert('RGBA'); im.putalpha(m); return im
def menos(a, b): return ImageChops.multiply(a, ImageChops.invert(b))
def mais(*m):
    o = m[0]
    for x in m[1:]: o = ImageChops.lighter(o, x)
    return o
def aperta(m, a, b): return m.point(lambda v: int(np.clip((v / 255 - a) / (b - a), 0, 1) * 255))
def cresce(m, n): return m.filter(ImageFilter.MaxFilter(2 * n + 1) if n > 0 else ImageFilter.MinFilter(-2 * n + 1))


def maior(m, corte=110, folga=10):
    """fica só com a mancha maior da máscara: some a sujeira solta do recorte automático"""
    from scipy import ndimage as nd
    q = m.resize((m.width // 4, m.height // 4), Image.BOX); L, n = nd.label(np.asarray(q) > corte)
    if n < 2: return m
    k = int(np.argmax(nd.sum(np.ones(L.shape), L, range(1, n + 1)))) + 1; r = Image.fromarray(((L == k) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(2 * (folga // 4) + 3)).resize(m.size, Image.BILINEAR); return ImageChops.multiply(m, r)


def dobra(im, base, graus, lado=1):
    """entorta a ponta: acima de base=(x, y), em pontos, o eixo da peça vira um arco de "graus" para o lado (1 direita, -1 esquerda), como gorro que cai"""
    from scipy.ndimage import map_coordinates
    a = np.asarray(im, 'float32'); h, w = a.shape[:2]; x0, y0 = base; th = np.radians(graus); R = y0 / th; Y, X = np.mgrid[0:h, 0:w].astype('float32'); vx, vy = R - (X - x0) * lado, y0 - Y; phi = np.arctan2(vy, vx); r = np.hypot(vx, vy)
    cima = vy > 0; sx = np.where(cima, x0 + lado * (R - r), X); sy = np.where(cima, y0 - phi * R, Y); fora = cima & ((phi > th) | (phi < 0)); c = a[..., None] if a.ndim == 2 else a; al = c[..., 3:4] / 255 if c.shape[2] == 4 else None; q = np.concatenate([c[..., :3] * al, c[..., 3:4]], 2) if al is not None else c
    o = np.stack([map_coordinates(q[..., k], [sy, sx], order=1, cval=0) for k in range(q.shape[2])], 2); o[fora] = 0
    if al is not None: o[..., :3] = o[..., :3] / np.maximum(o[..., 3:4] / 255, 1e-3)
    return Image.fromarray(o.clip(0, 255).astype('uint8').squeeze())


def tom(im, rgb=(1, 1, 1), sat=1., gama=1., con=1.):
    a = im.getchannel('A') if im.mode == 'RGBA' else None; c = ImageEnhance.Contrast(ImageEnhance.Color(im.convert('RGB')).enhance(sat)).enhance(con); v = np.clip((np.asarray(c, 'float32') / 255) ** (1 / gama) * np.array(rgb, 'float32'), 0, 1); c = Image.fromarray((v * 255).astype('uint8'))
    if a: c = c.convert('RGBA'); c.putalpha(a)
    return c


def grao(tam, forca=6, sem=3, borra=.8):
    r = np.random.default_rng(sem).normal(size=(tam[1] // 2 + 1, tam[0] // 2 + 1)); r = Image.fromarray((np.clip(r * 40 + 128, 0, 255)).astype('uint8')).filter(ImageFilter.GaussianBlur(borra)).resize(tam, Image.BICUBIC); return (np.asarray(r, 'float32') - 128) / 40 * forca


def tampa(im, m, forca=5, sem=3):
    import viva
    im = im.convert('RGB'); q = 4; p = im.resize((im.width // q, im.height // q), Image.LANCZOS); r = viva.tampar(p, m.resize(p.size, Image.BILINEAR)).permute(1, 2, 0).numpy(); r = Image.fromarray((np.clip(r, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(5)).resize(im.size, Image.BICUBIC)
    r = Image.fromarray(np.clip(np.asarray(r, 'float32') + grao(im.size, forca, sem)[..., None], 0, 255).astype('uint8')); return Image.composite(r, im, cresce(m, 4).filter(ImageFilter.GaussianBlur(6)))


class Pecas:
    """grava as peças em quadros/pecas e lembra o lugar de cada camada"""
    def __init__(s, pasta): s.P = pathlib.Path(pasta); s.O = s.P / 'quadros/pecas'; s.O.mkdir(parents=True, exist_ok=True); s.arq = s.P / 'pecas.json'; s.d = json.loads(s.arq.read_text()) if s.arq.exists() else {}; s.velho = json.dumps(s.d); s.velho = json.loads(s.velho)
    def grava(s, nome, im, alto=None, folga=4):
        """peça solta, sem sobras"""
        b = im.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox(); b = (max(0, b[0] - folga), max(0, b[1] - folga), min(im.width, b[2] + folga), min(im.height, b[3] + folga)); o = im.crop(b); e = 1.
        if alto and o.height != alto: e = alto / o.height; o = o.resize((max(1, round(o.width * e)), alto), Image.LANCZOS)
        o.save(s.O / f'{nome}.png'); s.d[nome] = dict(palco=list(im.size), caixa=list(b), tam=list(o.size)); return o
    def fecha(s):
        """grava só o que mudou: dá para rodar várias funções do pecas.py ao mesmo tempo, cada uma no seu processo"""
        import fcntl, os
        with open(str(s.arq) + '.trava', 'w') as t:
            fcntl.flock(t, fcntl.LOCK_EX); d = json.loads(s.arq.read_text()) if s.arq.exists() else {}; d.update({n: v for n, v in s.d.items() if s.velho.get(n) != v}); q = pathlib.Path(str(s.arq) + '.novo'); q.write_text(json.dumps(d, ensure_ascii=False, indent=0)); os.replace(q, s.arq); s.d = d; s.velho = json.loads(json.dumps(d))


def ver(P, camadas, fundo=(70, 95, 120), palco=None):
    """junta camadas já gravadas para conferir no olho"""
    d = json.loads((pathlib.Path(P) / 'pecas.json').read_text()); w, h = palco or d[camadas[0]]['palco']; T = Image.new('RGBA', (w, h), fundo + (255,))
    for c in camadas:
        q = d[c]; i = Image.open(pathlib.Path(P) / f'quadros/pecas/{c}.png'); b = q['caixa']; i = i.resize((b[2] - b[0], b[3] - b[1]), Image.LANCZOS); T.alpha_composite(i, (b[0], b[1]))
    return T.convert('RGB')
