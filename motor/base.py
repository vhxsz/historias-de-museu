"""Receitas prontas de peças: fundos, faixas, placas, carimbos e gente que pisca, sem desenhar nada à mão.
No pecas.py do vídeo:
    import os, pathlib, sys; sys.path.insert(0, os.environ['MOTOR']); P = pathlib.Path(__file__).resolve().parent
    from base import *; B = Base(P)
    B.prontas()                                                         # raios, brilho, fumaça, moeda, papel picado, lágrima, seta, vela, mesa, medalha, clarão
    B.faixas((150, 24, 36))                                             # letreiro na cor do episódio (faixa e faixa1)
    B.gente('mulher', 'baldung', olhos=[(x, y, a, b, g), ...])          # recorta pelo macOS e faz as pálpebras: mulher, mulher_p0, mulher_p1. Pontos da pintura em quadros/
    B.gente('casal', 'durer', contorno=[(x, y), ...])                   # recorte traçado à mão, quando o macOS erra
    B.gravura('par', 'beham', caixa=(x0, y0, x1, y1), cor=(...))        # figura de gravura em papel claro: fica com o papel dentro dela
    B.fundo('azul', (112, 188, 226))                                    # parede lisa com luz. Aceita motivos repetidos, mas parede lisa ou pedaço de pintura fica melhor
    B.cena('praca', 'bruegel', (x0, y0, x1, y1))                        # pedaço de pintura como cenário em pé (9:16)
    B.placa('pl_stop', [('PROIBIDO', .34, 230, CREME), ('DANÇAR', .70, 260, AMARELO)], fundo=VERM)
    B.carimbo('falhou', 'NÃO DEU CERTO'); B.cartaz('receita', [...])    # carimbo de tinta; papel antigo com letras
    B.folha('conferir-pecas.jpg')                                       # grava as medidas e põe todas as peças numa folha: olhe antes de montar
Peça especial (objeto que só existe nesta história) continua podendo ser feita com adereco.py: tubo, torno, relevo, pincel, nuvem, metal."""
import json, pathlib, re, shutil
from PIL import ImageOps
from adereco import *
import viva
from casa import REC
VAZIO = (0, 0, 0, 0); CREME, TINTA, VERM, AMARELO, AZUL, VERDE = (250, 243, 226), (40, 26, 20), (200, 34, 38), (250, 206, 100), (24, 70, 122), (28, 104, 66)


def pinta(t): y, x = np.mgrid[0:t[1], 0:t[0]].astype('float32'); return y, x
def caixa_(t, x0, y0, x1, y1, r): m = Image.new('L', (t[0] * 2, t[1] * 2), 0); ImageDraw.Draw(m).rounded_rectangle((x0 * 2, y0 * 2, x1 * 2, y1 * 2), r * 2, fill=255); return m.resize(t, Image.LANCZOS)
def reduz(im, larg): return im.resize((round(larg), max(1, round(im.height * larg / im.width))), Image.LANCZOS)


class Base(Pecas):
    def abre(s, n): return Image.open(s.P / f'quadros/{n}.png').convert('RGB')
    def peca(s, n): return Image.open(s.O / f'{n}.png').convert('RGBA')
    def visao(s, n, a=.45, b=.88, enc=-1): return aperta(cresce(Image.open(viva.mascara(s.P, n)).convert('L').resize(s.abre(n).size, Image.BICUBIC), enc), a, b)

    def prontas(s):
        for a in sorted((REC / 'pecas').glob('*.png')): shutil.copy2(a, s.O / a.name)
        s.d.update(json.loads((REC / 'pecas/medidas.json').read_text()))

    def faixas(s, cor=(150, 24, 36), ponta=None, fio=OURO):
        p = ponta or tuple(int(v * .72) for v in cor); s.grava('faixa', faixa_(330, cor, p, fio)); s.grava('faixa1', faixa_(206, cor, p, fio))

    def gente(s, nome, de, olhos=(), contorno=None, fora=None, luz=1.08, sat=1.08, cor=(1, 1, 1), limite=(.45, .88, -1), so_maior=1, borda=0, liso=0, tira=(), cilio=(58, 36, 26), muda=None):
        """fora = lista de contornos a tirar; tira = cores do fundo que sobraram na beirada [(r, g, b, tolerância)]; liso = 4 arredonda o contorno; muda = função que recebe e devolve a imagem (trocar cor da roupa, por exemplo)"""
        im = tom(s.abre(de), cor, gama=luz, sat=sat); im = muda(im) if muda else im; m = peg(im.size, contorno, 1.4, liso) if contorno else s.visao(de, *limite)
        if tira:
            a = np.stack([nd.gaussian_filter(num(s.abre(de))[..., k], 1.5) for k in range(3)], 2); q = np.zeros(a.shape[:2], bool)
            for r, g, b, t in tira: q |= np.sqrt(((a - (r, g, b)) ** 2).sum(2)) < t
            q = nd.binary_closing(q, iterations=3); f_ = num(m) < 128; L, _ = nd.label(q | f_); q &= np.isin(L, np.unique(L[f_])); q = nd.binary_dilation(nd.binary_opening(q, iterations=2), iterations=4); q = nd.gaussian_filter(q.astype('float32'), 7); m = img(num(m) * (1 - np.clip((q - .42) / .16, 0, 1)))
        for z in fora or []: m = menos(m, peg(im.size, z, 2))
        m = maior(m) if so_maior else m; c = com(im, m); s.grava(nome, tinta(c, borda) if borda else c)
        for i, e in enumerate(olhos): s.grava(f'{nome}_p{i}', palpebra(im, *e, cilio=cilio))
        return c

    def gravura(s, nome, de, caixa=None, contorno=None, cor=None, papel=(250, 236, 204), corte=30, fecha=9, borda=5, alto=1400):
        """figura impressa em papel claro: acha o traço, fecha os vãos e pinta por dentro. cor = tinta da roupa por cima do papel, opcional"""
        im = s.abre(de); im = im.crop(caixa) if caixa else im; k = alto / im.height; im = im.resize((round(im.width * k), alto), Image.LANCZOS); g = num(im.convert('L')); fundo = nd.gaussian_filter(nd.maximum_filter(g, 41), 20); tr = fundo - g
        if contorno: ox, oy = (caixa or (0, 0))[:2]; m = peg(im.size, [((x - ox) * k, (y - oy) * k) for x, y in contorno], 1.4)
        else: b = nd.binary_closing(np.pad(tr > corte, 40), iterations=fecha)[40:-40, 40:-40]; b = nd.binary_opening(nd.binary_fill_holes(b), iterations=3); L, n = nd.label(b); b = L == 1 + int(np.argmax(nd.sum(b, L, range(1, n + 1)))); m = img(nd.gaussian_filter(b.astype('float32'), 1.4) * 255)
        t = np.clip(tr / 165, 0, 1)[..., None] ** 1.15; c = np.array(papel, 'float32') * (1 if cor is None else np.array(cor) / 255); o = com(img(c * (1 - t) + np.array([38, 24, 18]) * t), m); o = ImageOps.expand(o, borda + 4, VAZIO); s.grava(nome, tinta(o, borda)); return o

    def fundo(s, nome, cor, motivos=(), passo=300, larg=120, forca=1., risca=0, sem=4):
        """papel de parede claro com motivos repetidos (peças já gravadas). forca = opacidade do motivo"""
        t = (1500, 2667); y, x = pinta(t); fio = ruido(t, 26, .7, sem) * .5 + ruido(t, .7, 9, sem + 1) * .5; b = np.array(cor)[None, None] * (1 + .02 * fio + risca * np.clip(np.sin(x / 150 * np.pi) * 3, -1, 1) + .018 * ruido(t, 160, 90, sem + 2))[..., None]; b *= (1.08 - .26 * np.hypot((x - 660) / 1500, (y - 1000) / 2300))[..., None]; T = img(b).convert('RGBA'); M = []
        for i, n in enumerate(motivos):
            q = s.peca(n) if isinstance(n, str) else n; q = reduz(q, larg if q.width >= q.height else larg * q.width / q.height); q = ImageOps.mirror(q) if i % 2 else q
            if forca < 1: q.putalpha(q.getchannel('A').point(lambda v: int(v * forca)))
            z = Image.new('RGBA', q.size, VAZIO); z.putalpha(q.getchannel('A').point(lambda v: int(v * .24))); M.append((borra(ImageOps.expand(z, 10, VAZIO), 5), q))
        for j in range(-1, t[1] // (passo // 2) + 2) if M else ():
            for i in range(-1, t[0] // passo + 2):
                z, q = M[j % len(M)]; X, Y = round((i + (.5 if j % 2 else 0)) * passo + 75 - q.width / 2), round(j * passo / 2 + 60 - q.height / 2)
                for p, d in ((z, -4), (q, 0)):
                    c = (max(0, -X - d), max(0, -Y - d), min(p.width, t[0] - X - d), min(p.height, t[1] - Y - d))
                    if c[2] > c[0] and c[3] > c[1]: T.alpha_composite(p.crop(c), (max(0, X + d), max(0, Y + d)))
        T.convert('RGB').save(s.P / f'quadros/{nome}.png', compress_level=1)

    def cena(s, nome, de, caixa, luz=1.12, sat=1.08, alto=2400):
        """caixa em pontos da pintura; vira 9:16 cortando o que sobra pelos lados"""
        x0, y0, x1, y1 = caixa; h = y1 - y0; w = h * 9 / 16
        if w > x1 - x0: w = x1 - x0; h = w * 16 / 9; y0 = max(0, (y0 + y1 - h) / 2)
        else: x0 = (x0 + x1 - w) / 2
        i = s.abre(de); i = i.crop((round(x0), round(y0), round(min(i.width, x0 + w)), round(min(i.height, y0 + h)))); tom(i.resize((round(alto * 9 / 16), alto), Image.LANCZOS), gama=luz, sat=sat).save(s.P / f'quadros/{nome}.png', compress_level=1)

    def placa(s, nome, linhas, w=1160, h=640, fundo=CREME, borda=OURO, fio=18):
        """placa esmaltada: linhas = [(texto, altura na placa de 0 a 1, tamanho, cor)]"""
        t = (w, h); M = caixa_(t, 8, 8, w - 9, h - 9, 54); di = nd.distance_transform_edt(num(M) > 128); de, br = relevo(np.sqrt(np.clip(di / 24, 0, 1)) * 18, 1.); o = img(np.array(fundo)[None, None] * (.56 + .62 * de)[..., None] + br[..., None] * 60).convert('RGBA'); d = ImageDraw.Draw(o); d.rounded_rectangle((34, 34, w - 35, h - 35), 34, outline=borda, width=fio)
        for x, y, a, c in linhas: letreiro(d, x, w / 2, h * y, a, c, SPARTAN, 0, w - 170)
        o.putalpha(M); s.grava(nome, tinta(ImageOps.expand(o, 8, VAZIO), 6))

    def cartaz(s, nome, linhas, w=1000, h=1240, cor=(240, 224, 186), sem=5):
        """papel antigo rasgado com letras de livro: mesmas linhas da placa"""
        c, m = rasgado(w, h, sem, cor); d = ImageDraw.Draw(c); d.rectangle((60, 60, w - 61, h - 61), outline=(96, 62, 38), width=6)
        for x, y, a, k in linhas: letreiro(d, x, w / 2, h * y, a, k, CASLON, 2, w - 200)
        s.grava(nome, tinta(ImageOps.expand(com(c, m), 8, VAZIO), 4))

    def carimbo(s, nome, txt, cor=(196, 30, 34), larg=None): s.grava(nome, carimbo_(txt, larg or max(700, 150 * len(txt) + 160), cor=cor))
    def folha(s, saida, nomes=None): s.fecha(); folha_(s.O, nomes or [n for n in s.d if (s.O / f'{n}.png').exists() and not re.search(r'_p\d$', n)], saida, 260)
