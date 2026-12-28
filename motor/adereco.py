"""Adereços que servem para qualquer episódio: grãos, monte, saca de juta, papel antigo, letras impressas e pintadas, pálpebras, queixo que abre, multidão.
Antes cada pecas.py copiava isto do anterior. Agora:  from adereco import *   (já traz tudo do recorte.py)
graos_base() 10 grãos · despeja(T, pontos, tam, r) cola grãos com sombra · monte(w, h, tam) · juta(mascara, letra) pano de saco · carimbo · rasgado(w, h, sem) papel com beirada gasta -> (imagem, máscara)
letreiro(d, texto, x, y, alto, cor, fonte, traco, larg) texto centrado · pincel(im, traços, cor, larg) letra pintada · quadri(im, arte, 4 cantos) arte em perspectiva · incha aumenta um pedaço · rampa cor por altura
elipse · ruido · degrau · carimbo_ carimbo de tinta · faixa_ faixa de letreiro · folhinha · clareia_ clareia só o quase preto · parede_ parede clara de museu
palpebra(im, x, y, a, b, g) olho fechado · queixo(im, contorno, boca) queixo de boneco que cai · tinge(im, matiz) troca a cor da roupa sem mexer na pele"""
import colorsys, math, pathlib, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd
from recorte import *
borra = lambda i, r: i.filter(ImageFilter.GaussianBlur(r)); num = lambda i: np.asarray(i, 'float32'); img = lambda a: Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
from casa import FONTE, SERIFA; CASLON, SPARTAN = SERIFA, str(FONTE); LUZ = np.array([-.48, -.62, .62]); LUZ = LUZ / np.linalg.norm(LUZ)
def peg(tam, pts, macio=1.3, liso=0): w, h = tam; q = [(x / w, y / h) for x, y in pts]; return forma(tam, curva(q, liso) if liso else q, macio=macio)          # contorno em pontos da pintura


def relevo(h, forca=1.):
    """luz de cima e da esquerda sobre um mapa de altura: devolve claridade (0 a 1) e brilho"""
    gy, gx = np.gradient(h); n = np.stack([-gx * forca, -gy * forca, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); d = np.clip((n * LUZ).sum(2), 0, 1); v = LUZ + np.array([0, 0, 1.]); v = v / np.linalg.norm(v); return d, np.clip((n * v).sum(2), 0, 1) ** 26


def grao1(sem, lado=0, w=220):
    """um grão: lado 0 mostra o risco, lado 1 mostra as costas"""
    r = np.random.default_rng(sem); y, x = np.mgrid[0:w, 0:w].astype('float32'); x, y = (x / w - .5) * 2.12, (y / w - .5) * 2.12; a, b = 1., .70 + r.uniform(-.03, .04); q = (np.abs(x / a) ** 2.15 + np.abs(y / b) ** 2.15); z_ = np.sqrt(np.clip(1 - q, 0, 1)); h = z_ * (.62 if lado else .44); s = .11 * np.sin(x * 2.6 + r.uniform(-.3, .3)) + .02 * np.sin(x * 9); fd = np.exp(-(((y - s) / .055) ** 2)) * np.clip((1 - np.abs(x)) / .16, 0, 1)
    if not lado: h = h - .16 * fd - .05 * np.exp(-(((y - s) / .16) ** 2)) * np.clip((1 - np.abs(x)) / .2, 0, 1)
    h = h + num(borra(img(r.normal(128, 40, (w, w))), 5)) / 255 * .10; d, br = relevo(h * w / 2.12, 1.); n = num(borra(img(r.normal(128, 60, (w, w))), 1.1)) / 128 - 1; tom_ = r.uniform(.86, 1.16); base = np.array([112, 63, 33]) * tom_; c = base[None, None] * (.20 + 1.18 * d ** 1.1)[..., None] * (1 + .10 * n)[..., None]; c = c + br[..., None] * np.array([150, 118, 88]) * .62
    if not lado: c = c * (1 - .72 * fd[..., None]) + np.array([176, 128, 78]) * (.34 * np.exp(-(((y - s - .012) / .016) ** 2)) * np.clip((1 - np.abs(x)) / .2, 0, 1))[..., None]
    o = img(c).convert('RGBA'); o.putalpha(img(np.clip((1 - q) * 22, 0, 1) * 255)); return o


BASE = []
def graos_base():
    if not BASE: BASE.extend(grao1(i, 1 if i % 5 == 4 else 0) for i in range(10))
    return BASE


def despeja(T, pts, tam, r, luz=None):
    """cola grãos nos pontos (x, y), do fundo para a frente, cada um com a sua sombra"""
    B = graos_base(); som = Image.new('RGBA', (round(tam * 1.5), round(tam * 1.5)), (18, 9, 5, 0)); m = Image.new('L', som.size, 0); ImageDraw.Draw(m).ellipse((tam * .22, tam * .30, tam * 1.28, tam * 1.20), fill=165); som.putalpha(borra(m, tam * .13))
    for x, y in pts:
        g = B[int(r.integers(len(B)))]; e = tam * r.uniform(.90, 1.12); i = g.resize((round(e), round(e)), Image.LANCZOS).rotate(float(r.uniform(0, 360)), Image.BICUBIC, expand=True); k = luz(x, y) if luz else 1.
        if abs(k - 1) > .02: a = num(i); a[..., :3] *= k; i = Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')
        T.alpha_composite(som, (max(0, round(x - som.width / 2)), max(0, round(y - som.height / 2 + tam * .10)))) if 0 <= x - som.width / 2 and x + som.width / 2 < T.width and 0 <= y - som.height / 2 and y + som.height * .62 < T.height else None; px, py = round(x - i.width / 2), round(y - i.height / 2)
        if px >= 0 and py >= 0 and px + i.width <= T.width and py + i.height <= T.height: T.alpha_composite(i, (px, py))


def monte(w, h, tam, sem=1, topo=lambda x: 1 - abs(2 * x - 1) ** 1.7, n=None):
    """monte de grãos: topo(x) de 0 a 1 é a altura do monte em cada x"""
    r = np.random.default_rng(sem); T = Image.new('RGBA', (w, h), (0, 0, 0, 0)); M = tam * .8; f = lambda x: h - M - (h - 2 * M) * max(0., topo(x)); miolo = Image.new('L', (w, h), 0); ImageDraw.Draw(miolo).polygon([(M + (w - 2 * M) * i / 80, f(i / 80) + tam * .25) for i in range(81)] + [(w - M, h - M * .6), (M, h - M * .6)], fill=255); T.paste(Image.new('RGBA', (w, h), (40, 20, 11, 255)), (0, 0), borra(miolo, 2)); passo = tam * .40; pts = []; y = M
    while y < h - M * .7:
        for x in np.arange(M, w - M, passo * 1.25):
            X, Y = x + r.normal(0, passo * .34), y + r.normal(0, passo * .30); u = (X - M) / (w - 2 * M)
            if 0 <= u <= 1 and Y > f(u): pts.append((X, Y))
        y += passo
    pts.sort(key=lambda p: p[1]); despeja(T, pts, tam, r, lambda x, y: .74 + .46 * (1 - (y / h)) - .22 * (x / w)); return T


def juta(M, letra=None, sem=1, fundo=.36, dobras=1., base=(186, 145, 92)):
    """pano de saco inchado: M é a máscara; o tecido acompanha o volume"""
    w, h = M.size; m = num(M) / 255; d = nd.distance_transform_edt(m > .5); R = fundo * min(w, h); k = np.clip(d / R, 0, 1); alt = np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)) * R * .80; r = np.random.default_rng(sem); g1 = nd.gaussian_filter(r.normal(0, 1, (h, w)), (60, 26)); g1 /= g1.std(); g2 = nd.gaussian_filter(r.normal(0, 1, (h, w)), (16, 46)); g2 /= g2.std(); g3 = nd.gaussian_filter(r.normal(0, 1, (h, w)), 9); g3 /= g3.std(); alt = nd.gaussian_filter(alt, 7) + dobras * (5.6 * g1 + 1.5 * g2 + .35 * g3) * np.clip(d / 40, 0, 1)
    dif, _ = relevo(alt, 1.15); y, x = np.mgrid[0:h, 0:w].astype('float32'); gy, gx = np.gradient(nd.gaussian_filter(alt, 5)); u, v = x + gx * 16, y + gy * 16; p = 7.4; tr = np.sin(2 * np.pi * u / p) * np.sin(2 * np.pi * v / p); fio_ = nd.gaussian_filter(r.normal(0, 1, (h, w)), (.6, 7)); fio_ /= fio_.std(); fio2 = nd.gaussian_filter(r.normal(0, 1, (h, w)), (7, .6)); fio2 /= fio2.std(); tec = 1 + .15 * tr + .055 * fio_ + .055 * fio2; c = np.array(base)[None, None] * (.27 + 1.02 * dif ** 1.05)[..., None] * tec[..., None]
    if letra is not None:
        t = nd.map_coordinates(num(letra) / 255, [y + gy * 14, x + gx * 14], order=1); t = t * np.clip(.80 + .22 * tr + .16 * fio_, 0, 1); c = c * (1 - .80 * t[..., None]) + np.array([40, 24, 18]) * (.80 * t * (.5 + .6 * dif))[..., None]
    b = np.clip(1 - d / 11, 0, 1) * .35; c = c * (1 - b[..., None]); return com(img(c), M)


def carimbo(tam, linhas):
    """letras de estêncil no pano: [(texto, x, y, altura)]"""
    T = Image.new('L', tam, 0); d = ImageDraw.Draw(T)
    for t, x, y, a in linhas:
        f = ImageFont.truetype(SPARTAN, a); b = d.textbbox((0, 0), t, font=f); d.text((x - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2), t, 255, font=f)
        for i in range(1, 3): xx = x - (b[2] - b[0]) / 2 + (b[2] - b[0]) * i / 3; d.line([(xx, y - a), (xx, y + a)], fill=0, width=max(3, a // 26))
    return T


def letreiro(d, txt, x, y, alto, cor, fonte=CASLON, traco=0, larg=None):
    f = ImageFont.truetype(fonte, alto); b = d.textbbox((0, 0), txt, font=f, stroke_width=traco)
    if larg and b[2] - b[0] > larg: f = ImageFont.truetype(fonte, int(alto * larg / (b[2] - b[0]))); b = d.textbbox((0, 0), txt, font=f, stroke_width=traco)
    d.text((x - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2), txt, cor, font=f, stroke_width=traco, stroke_fill=cor)


def rasgado(w, h, sem, cor=(236, 222, 188), k=30, fora=6):
    r = np.random.default_rng(sem); n = grao((w, h), 1, sem, 30) * 5 + grao((w, h), 1, sem + 1, 4) * 3 + grao((w, h), 1, sem + 2, .8) * 3; c = img(np.array(cor)[None, None] + n[..., None]); q = lambda: np.abs(r.normal(0, fora, k)) + 5; m = forma((w, h), [(i / k, a / h) for i, a in enumerate(q())] + [(1 - a / w, i / k) for i, a in enumerate(q())] + [(1 - i / k, 1 - a / h) for i, a in enumerate(q())] + [(a / w, 1 - i / k) for i, a in enumerate(q())], macio=1.3); return c, m


def incha(im, cx, cy, r, k, alto=1.):
    """aumenta um pedaço (olho) com a borda macia"""
    a = num(im.convert('RGB')); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype('float32'); dx, dy = x - cx, (y - cy) / alto; q = np.clip(1 - (dx * dx + dy * dy) / (r * r), 0, 1); q = q * q * (3 - 2 * q); e = 1 + k * q; b = (int(max(0, cx - r)), int(max(0, cy - r * alto)), int(cx + r) + 1, int(cy + r * alto) + 1); s = np.s_[b[1]:b[3], b[0]:b[2]]; o = a.copy()
    for c in range(3): o[s + (c,)] = nd.map_coordinates(a[..., c], [cy + (y[s] - cy) / e[s], cx + dx[s] / e[s]], order=3, mode='nearest')
    return img(o)


def pincel(im, tracos, cor, larg, sem=2, seco=.35):
    """letras pintadas: cada traço é uma pincelada com a tinta mais grossa nas beiradas e falhas no meio"""
    r = np.random.default_rng(sem); w, h = im.size; M = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(M)
    for t in tracos:
        q = curva(t, 14, False) if len(t) > 2 else [tuple(np.array(t[0]) + (np.array(t[1]) - np.array(t[0])) * k) for k in np.linspace(0, 1, 24)]
        for i, (x, y) in enumerate(q): e = larg * (1 + .16 * math.sin(i * .9 + r.uniform(0, 1)) + r.normal(0, .05)); x, y = x + r.normal(0, .5), y + r.normal(0, .5); d.ellipse((2 * x - e, 2 * y - e, 2 * x + e, 2 * y + e), fill=255)
    M = M.resize((w, h), Image.LANCZOS); m = num(M) / 255; n = nd.gaussian_filter(r.normal(0, 1, (h, w)), (1.0, 3.2)); n /= n.std(); alt = nd.gaussian_filter(m, 1.6) * 7 + n * .9; df, br = relevo(alt, 1.); c = np.array(cor)[None, None] * (.52 + .66 * df)[..., None] * (1 + .10 * n)[..., None] + br[..., None] * 60; k = m * np.clip(1 - seco * np.clip(n - .9, 0, 1), 0, 1); return img(num(im.convert('RGB')) * (1 - k[..., None]) + c * k[..., None])


def rampa(f, pts):
    x = [p[0] for p in pts]; return np.stack([np.interp(f, x, [p[1][c] for p in pts]) for c in range(3)], 2)


def quadri(im, art, Q_, forca=1.):
    """põe a arte plana dentro de quatro cantos da pintura, em perspectiva"""
    w, h = art.size; A, B = [], []
    for (X, Y), (u, v) in zip(Q_, ((0, 0), (w, 0), (w, h), (0, h))): A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]; B += [u, v]
    return art.convert('RGB').transform(im.size, Image.PERSPECTIVE, np.linalg.solve(np.array(A, float), np.array(B, float)).tolist(), Image.BICUBIC)


def palpebra(im, x, y, a, b, g=0, cilio=(58, 36, 26), forca=1.):
    """olho fechado: a pele de cima desce até a linha dos cílios. x, y centro do olho; a, b meia largura e meia altura; g inclinação em graus. Devolve a camada (RGBA do tamanho da pintura)"""
    w, h = im.size; R = int(a * 2.6); z = (max(0, int(x - R)), max(0, int(y - R)), min(w, int(x + R)), min(h, int(y + R))); c = im.convert('RGB').crop(z); q = c.size; X, Y = x - z[0], y - z[1]; co, se = math.cos(math.radians(g)), math.sin(math.radians(g))
    yy, xx = np.mgrid[0:q[1], 0:q[0]].astype('float32'); u, v = ((xx - X) * co + (yy - Y) * se) / a, (-(xx - X) * se + (yy - Y) * co) / b; cobre = np.clip((1.18 - np.sqrt(np.clip(np.abs(u), 0, 9) ** 2.4 + np.clip(np.abs(v), 0, 9) ** 2.4)) * 5, 0, 1)
    # a pele vem de cima (pálpebra) e de baixo (olheira), misturadas pela altura
    t = np.clip((v + 1.2) / 2.4, 0, 1); n = num(c); cima = np.stack([nd.map_coordinates(nd.gaussian_filter(n[..., k], 2.2), [Y - b * 1.42 + (yy - Y) * .10, xx], order=1, mode='nearest') for k in range(3)], 2); baixo = np.stack([nd.map_coordinates(nd.gaussian_filter(n[..., k], 2.2), [Y + b * 1.75 + (yy - Y) * .10, xx], order=1, mode='nearest') for k in range(3)], 2); s = np.clip((v - .30) / .55, 0, 1)[..., None]; pele = cima * (1 - s) + baixo * s
    pele *= (1 + .10 * np.exp(-((v + .05) / .38) ** 2) * np.clip(1 - u * u, 0, 1) * forca)[..., None]; cil = .62 * (1 - np.clip(u, -1, 1) ** 2); lin = np.exp(-((v - cil) / .15) ** 2) * np.clip((1.08 - np.abs(u)) * 5, 0, 1); dob = np.exp(-((v + .92 - .30 * u * u) / .16) ** 2) * np.clip((1.0 - np.abs(u)) * 4, 0, 1); pele = pele * (1 - .80 * lin[..., None]) + np.array(cilio) * (.80 * lin)[..., None]; pele *= (1 - .26 * dob)[..., None]; pele += grao(q, 3, 7)[..., None]
    o = Image.new('RGBA', im.size, (0, 0, 0, 0)); o.paste(com(img(pele), img(nd.gaussian_filter(cobre, 1.4) * 255)), z[:2]); return o


def queixo(im, contorno, boca, dente=1, lingua=(168, 66, 58), fundo=(38, 12, 10), macio=1.6):
    """boca de boneco: "contorno" é o queixo inteiro (começa e acaba na linha da boca) e "boca" a linha entre os lábios, da esquerda para a direita. Devolve (rosto com o vão escuro, queixo solto); o queixo desce no montagem.py"""
    w, h = im.size; a = im.getchannel('A') if im.mode == 'RGBA' else None; r = im.convert('RGB'); m = peg((w, h), contorno, macio); x0, x1 = min(p[0] for p in contorno), max(p[0] for p in contorno); y0 = min(p[1] for p in boca); y1 = max(p[1] for p in contorno); yy, xx = np.mgrid[0:h, 0:w].astype('float32'); t = np.clip((yy - y0) / max(1, y1 - y0), 0, 1); c = np.array(fundo)[None, None] * (1.15 - .6 * t)[..., None]
    cx, L = (x0 + x1) / 2, (x1 - x0) / 2; li = np.exp(-(((xx - cx) / (L * .62)) ** 2 + ((yy - (y0 + (y1 - y0) * .72)) / ((y1 - y0) * .34)) ** 2) * 1.2); li = np.clip((li - .34) * 6, 0, 1)[..., None]; c = c * (1 - li) + np.array(lingua) * (.72 + .5 * (1 - t))[..., None] * li
    if dente: lb = np.interp(xx[0], [p[0] for p in boca], [p[1] for p in boca])[None]; d = np.clip((lb + (y1 - y0) * .17 - yy) / 2, 0, 1) * np.clip((L * .80 - np.abs(xx - cx)) / 6, 0, 1); ri = 1 - .22 * np.exp(-(((xx - x0) % (L / 4.2)) / 2.2) ** 2); c = c * (1 - d[..., None]) + np.array([222, 206, 172]) * (ri * d)[..., None]
    v = Image.composite(img(c), r, m); q = com(r, m)
    if a: v = v.convert('RGBA'); v.putalpha(a); q.putalpha(ImageChops.multiply(m, a))
    return v, q


def tinge(im, gira, sat=1., luz=1., pele=1, topo=0.):
    """muda a cor da roupa girando o matiz (0 a 1); com pele=1 poupa os tons de pele; topo=.3 não toca nos 30% de cima (rosto e pescoço)"""
    a = num(im.convert('RGB')) / 255; mx, mn = a.max(2), a.min(2); d = mx - mn; s = np.where(mx > 0, d / np.maximum(mx, 1e-5), 0); r, g, b = a[..., 0], a[..., 1], a[..., 2]; dd = np.maximum(d, 1e-5); hh = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) / 6; k = np.ones_like(hh)
    if pele: k = 1 - np.exp(-(np.minimum(np.abs(hh - .088), 1 - np.abs(hh - .088)) / .055) ** 4) * np.clip((.80 - s) / .12, 0, 1) * np.clip((mx - .25) / .15, 0, 1); k = nd.gaussian_filter(k, 2)
    if topo: k = k * np.clip((np.arange(a.shape[0]) / a.shape[0] - topo) / .05, 0, 1)[:, None]
    h2 = (hh + gira) % 1; s2 = np.clip(s * sat, 0, 1); v2 = np.clip(mx * luz, 0, 1); i = np.floor(h2 * 6); f_ = h2 * 6 - i; p_, q_, t_ = v2 * (1 - s2), v2 * (1 - f_ * s2), v2 * (1 - (1 - f_) * s2); i = i.astype(int) % 6; o = np.stack([np.choose(i, [v2, q_, p_, p_, t_, v2]), np.choose(i, [t_, v2, v2, q_, p_, p_]), np.choose(i, [p_, p_, t_, v2, v2, q_])], 2); o = a * (1 - k[..., None]) + o * k[..., None]; o = img(o * 255)
    if im.mode == 'RGBA': o = o.convert('RGBA'); o.putalpha(im.getchannel('A'))
    return o


def tabua(w, h, sem, cor=(158, 104, 58), veio=60):
    """madeira com veios deitados"""
    r = np.random.default_rng(sem); a = nd.gaussian_filter(r.normal(0, 1, (h, w)), (1.6, veio)); a /= a.std(); b = nd.gaussian_filter(r.normal(0, 1, (h, w)), (7, veio * 2.6)); b /= b.std(); return np.array(cor)[None, None] * (1 + .10 * a + .10 * b)[..., None]


def folha_(O, nomes, saida, alto=430, larg=2000, fundo=(70, 112, 84)):
    """folha de conferência das peças prontas"""
    L, l, x = [], [], 0
    for n in nomes:
        i = Image.open(pathlib.Path(O) / f'{n}.png').convert('RGBA'); f = Image.new('RGBA', i.size, fundo + (255,)); f.alpha_composite(i); f = f.convert('RGB').resize((max(1, round(i.width * alto / i.height)), alto), Image.LANCZOS); ImageDraw.Draw(f).text((5, 4), f'{n} {i.width}x{i.height}', fill=(255, 255, 120), stroke_width=1, stroke_fill=(0, 0, 0))
        if x + f.width > larg and l: L.append(l); l, x = [], 0
        l.append(f); x += f.width + 6
    L.append(l); R = Image.new('RGB', (max(sum(i.width + 6 for i in l) for l in L), len(L) * (alto + 6)))
    for r, l in enumerate(L):
        x = 0
        for i in l: R.paste(i, (x, r * (alto + 6))); x += i.width + 6
    R.save(saida, quality=88); print(saida, R.size)


def torno(tam, cx, y0, alto, perfil, tex, k=.15, brilho=(-.60, .09, .40), chapa=.40, sobe=.74):
    """corpo torneado (xícara, caneca, bule) visto um pouco de cima: perfil = [(v, raio)] da borda (0) ao pé (1); tex = pintura plana da metade da frente, desenrolada; k = achatamento das elipses; brilho = (ângulo, largura, força)"""
    from scipy.interpolate import PchipInterpolator
    w, h = tam; y, x = np.mgrid[0:h, 0:w].astype('float32'); vv = np.linspace(0, 1, 1600); rr = PchipInterpolator(*zip(*perfil))(vv); R = lambda v: np.interp(v, vv, rr); v = (y - y0) / alto; r = R(v)
    for _ in range(16): u = np.clip((x - cx) / r, -1, 1); v = (y - y0 - k * r * np.sqrt(1 - u * u)) / alto; r = R(np.clip(v, 0, 1))
    u = np.clip((x - cx) / r, -1, 1); th = np.arcsin(u); m = np.clip(r - np.abs(x - cx) + .5, 0, 1) * np.clip(v * alto + .5, 0, 1) * np.clip((1 - v) * alto + .5, 0, 1); dr = (R(np.clip(v + .01, 0, 1)) - R(np.clip(v - .01, 0, 1))) / (.02 * alto); c = 1 / np.sqrt(1 + dr * dr); d = np.clip(np.sin(th) * c * LUZ[0] - dr * c * LUZ[1] + np.cos(th) * c * LUZ[2], 0, 1)
    t = num(tex.convert('RGB')); X, Y = np.clip(th / np.pi + .5, 0, 1) * (t.shape[1] - 1), np.clip(v, 0, 1) * (t.shape[0] - 1); cor = np.stack([nd.map_coordinates(t[..., i], [Y, X], order=1, mode='nearest') for i in range(3)], 2); cor = cor * (chapa + sobe * d)[..., None]
    if brilho: a, l, f = brilho; cor = cor + np.array([255, 248, 228]) * (f * np.exp(-((th - a) / l) ** 2) * np.clip(v / .08, 0, 1) * np.clip((.94 - v) / .10, 0, 1))[..., None]
    o = img(cor).convert('RGBA'); o.putalpha(img(m * 255)); return o


def tubo(tam, pts, raio, cor, brilho=.5):
    """alça, cano ou cordão: linha grossa e redonda por onde passam os pontos; raio = número ou lista (um por trecho)"""
    from scipy.spatial import cKDTree
    w, h = tam; q = np.array(curva(pts, 110, False), 'float32'); rr = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(raio)), raio) if isinstance(raio, (list, tuple)) else np.full(len(q), float(raio)); M = float(rr.max()) + 3; x0, y0, x1, y1 = max(0, int(q[:, 0].min() - M)), max(0, int(q[:, 1].min() - M)), min(w, int(q[:, 0].max() + M)), min(h, int(q[:, 1].max() + M)); yy, xx = np.mgrid[y0:y1, x0:x1].astype('float32'); d, i = cKDTree(q).query(np.stack([xx.ravel(), yy.ravel()], 1), workers=2); d, i = d.reshape(xx.shape), i.reshape(xx.shape); R = rr[i]; ox, oy = (xx - q[i, 0]) / R, (yy - q[i, 1]) / R; oz = np.sqrt(np.clip(1 - ox * ox - oy * oy, 0, 1)); l = np.clip(ox * LUZ[0] + oy * LUZ[1] + oz * LUZ[2], 0, 1); v = LUZ + np.array([0, 0, 1.]); v = v / np.linalg.norm(v); s = np.clip(ox * v[0] + oy * v[1] + oz * v[2], 0, 1) ** 24
    c = np.array(cor, 'float32')[None, None] * (.34 + .80 * l)[..., None] + np.array([255, 246, 226]) * (brilho * s)[..., None]; c = c + grao((x1 - x0, y1 - y0), 5, 9)[..., None]; o = Image.new('RGBA', tam, (0, 0, 0, 0)); p = img(c).convert('RGBA'); p.putalpha(img(np.clip(R - d + .5, 0, 1) * 255)); o.paste(p, (x0, y0)); return o


def tinta(im, larg=3, cor=(26, 19, 20), forca=.9):
    """contorno de tinta em volta da peça, como nos cartazes antigos"""
    a = im.getchannel('A'); f = cresce(a, larg); o = Image.new('RGBA', im.size, tuple(cor) + (0,)); o.putalpha(f.point(lambda v: int(v * forca))); o.alpha_composite(im); return o


def nuvem(w, h, sem=1, n=16, cor=((150, 140, 138), (252, 248, 238))):
    """fumaça de pintura: bolas de luz e sombra somadas, com a beirada macia"""
    r = np.random.default_rng(sem); y, x = np.mgrid[0:h, 0:w].astype('float32'); H_ = np.zeros((h, w), 'float32')
    for i in range(n): a = r.uniform(0, 2 * np.pi); q = r.uniform(0, .62) ** .7; e = r.uniform(.15, .27) * min(w, h); cx, cy = w / 2 + np.cos(a) * q * (w / 2 - e), h / 2 + np.sin(a) * q * (h / 2 - e); H_ = np.maximum(H_, np.sqrt(np.clip(e * e - (x - cx) ** 2 - (y - cy) ** 2, 0, None)))
    t = nd.gaussian_filter(r.normal(0, 1, (h, w)), 5); t /= t.std(); al = nd.gaussian_filter((H_ > 3).astype('float32'), 7); al = np.clip((al - .42) * 2.4 + t * .06, 0, 1); d, _ = relevo(nd.gaussian_filter(H_, 5) + t * 1.4, 1.); c = np.array(cor[0]) + (np.array(cor[1], 'float32') - np.array(cor[0])) * np.clip(d * 1.25 - .10, 0, 1)[..., None]; c += grao((w, h), 5, sem)[..., None]; o = img(c).convert('RGBA'); o.putalpha(img(al * 246)); return o


def metal(alt, paleta, forca=1., patina=(70, 118, 100), verde=.35, sem=3):
    """mapa de altura -> placa de metal (bronze): paleta = [(claridade, cor)]; o verde fica nos cantos fundos"""
    d, s = relevo(alt, forca); c = rampa(np.clip(d, 0, 1), paleta); fundo = np.clip((nd.gaussian_filter(alt, 16) - alt) / 7, 0, 1) * verde; c = c * (1 - fundo[..., None]) + np.array(patina) * (fundo * (.4 + .8 * d))[..., None] + np.array([255, 236, 190]) * (.55 * s)[..., None]; return img(c + grao(alt.shape[::-1], 6, sem)[..., None])


def herda(G, outra, nomes):
    """traz peças prontas de outro episódio (arquivo e medidas)"""
    import json, shutil
    o = pathlib.Path(outra); d = json.loads((o / 'pecas.json').read_text())
    for n in nomes: shutil.copy2(o / f'quadros/pecas/{n}.png', G.O / f'{n}.png'); G.d[n] = d[n]


# ------------------------------------------------ o que todo episódio repetia no pecas.py
OURO, COBRE = (226, 178, 84), (204, 112, 66)
def elipse(tam, cx, cy, a, b, macio=1.4): return peg(tam, [(cx + a * np.cos(t), cy + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 140, endpoint=False)], macio)
def ruido(tam, sy, sx, sem): n = nd.gaussian_filter(np.random.default_rng(sem).normal(0, 1, (tam[1], tam[0])), (sy, sx)); return n / n.std()
def degrau(y, a, b): k = np.clip((y - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)


def carimbo_(txt, larg, alto=360, cor=(196, 30, 34), sem=3, px=230):
    """carimbo de tinta, com falhas"""
    t = (larg, alto); M = Image.new('L', t, 0); d = ImageDraw.Draw(M); d.rounded_rectangle((14, 14, larg - 15, alto - 15), 40, outline=255, width=20); d.rounded_rectangle((46, 46, larg - 47, alto - 47), 26, outline=255, width=7); letreiro(d, txt, larg / 2, alto / 2, px, 255, SPARTAN, 0, larg - 150); n = ruido(t, 1.6, 1.6, sem) * .6 + ruido(t, 9, 9, sem + 1) * .5; f = np.clip(1.55 - n * .62, 0, 1) * (1 - .9 * (n > 1.75)); o = img(np.array(cor)[None, None] * (1 + .07 * ruido(t, 3, 3, sem + 2))[..., None]).convert('RGBA'); o.putalpha(img(num(borra(M, 1.1)) * f * .96)); return o


def faixa_(h, cor=(50, 36, 46), ponta=(38, 28, 36), fio=OURO, enfeite=None):
    """faixa de letreiro com duas pontas dobradas; h = 330 para duas linhas, 206 para uma. enfeite(d, X, y0, y1) desenha nas pontas"""
    t = (1040, h + 90); T = Image.new('RGBA', t, (0, 0, 0, 0)); d = ImageDraw.Draw(T); y0, y1 = 16, 16 + h; esc = lambda c, k: tuple(int(v * k) for v in c)
    for s_ in (0, 1): X = (lambda x: x) if s_ == 0 else (lambda x: t[0] - 1 - x); d.polygon([(X(6), y0 + 56), (X(150), y0 + 56), (X(150), y1 + 56), (X(6), y1 + 56), (X(56), (y0 + y1) / 2 + 56)], fill=ponta + (255,)); d.line([(X(6), y0 + 72), (X(150), y0 + 72)], fill=fio, width=7); d.line([(X(6), y1 + 40), (X(150), y1 + 40)], fill=fio, width=7); d.polygon([(X(84), y1), (X(150), y1), (X(150), y1 + 56)], fill=esc(ponta, .30) + (255,))
    d.rectangle((84, y0, t[0] - 85, y1), fill=cor + (255,)); d.rectangle((84, y0 + 14, t[0] - 85, y0 + 23), fill=fio); d.rectangle((84, y1 - 23, t[0] - 85, y1 - 14), fill=fio)
    if enfeite: [enfeite(d, X, y0, y1) for X in ((lambda x: x), (lambda x: t[0] - 1 - x))]
    a = num(T); n = ruido(t, 2, 16, 21); v = np.clip(1.16 - np.abs(np.arange(t[1])[:, None] - (y0 + h * .36)) / (h * 1.25), .72, 1.2); a[..., :3] = a[..., :3] * ((1 + .05 * n) * v)[..., None] + grao(t, 5, 3)[..., None]; return tinta(Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA'), 4)


def folhinha(sem, w=300, h=120):
    """folha verde deitada, para coroa e buquê"""
    from PIL import ImageOps
    y, x = np.mgrid[0:h, 0:w].astype('float32'); u = x / w; b = (np.sin(np.pi * np.clip(u, 0, 1) ** .8) * .46 + .001) * h; v = (y - h / 2 - 7 * np.sin(u * 3)) / b; alt = (1 - np.abs(v)) * 13 - 6 * np.exp(-(v / .09) ** 2) - 2.2 * np.abs(np.sin((u * 13 - np.abs(v) * 1.7) * np.pi)) ** 6; d, br = relevo(nd.gaussian_filter(alt, 1.4), 1.); c = np.array([(66, 104, 50), (52, 88, 46), (84, 118, 56), (96, 122, 62)][sem % 4])[None, None] * (.42 + .95 * d)[..., None] + br[..., None] * 46; o = img(c + grao((w, h), 4, sem)[..., None]).convert('RGBA'); o.putalpha(img(np.clip((1 - np.abs(v)) * b / 1.6, 0, 1) * 255)); return tinta(ImageOps.expand(o, 6, (0, 0, 0, 0)), 2)


def clareia_(im, corte=(.08, .40), g=1.4, cor=(1, 1, 1.03), poupa=None, liso=0):
    """clareia só o que é quase preto (véu, casaca). poupa = máscara do rosto; liso = tira o granulado da tela no pano escuro"""
    a = num(im.convert('RGB')) / 255; l = nd.gaussian_filter(a @ np.array([.30, .59, .11]), 5); k = 1 - np.clip((l - corte[0]) / (corte[1] - corte[0]), 0, 1); k = k * k * (3 - 2 * k)
    if poupa is not None: k = k * (1 - num(poupa) / 255)
    k = k[..., None]; b = np.stack([nd.gaussian_filter(a[..., i], liso) for i in range(3)], 2) if liso else a; c = b ** (1 / g); m = c.mean(2, keepdims=True); c = (c * .55 + m * .45) * np.array(cor); return img((a * (1 - k) + c * k) * 255)


def parede_(cor=(222, 216, 204), W_=1500, H_=2667):
    """parede clara de museu, com a luz vindo de cima"""
    b = np.array(cor)[None, None] * (1 + .018 * ruido((W_, H_), 3, 3, 4) + .022 * ruido((W_, H_), 90, 70, 5))[..., None]; yy, xx = np.mgrid[0:H_, 0:W_].astype('float32'); b *= (1.07 - .24 * np.hypot((xx - 640) / 1500, (yy - 900) / 2300))[..., None]; return img(b + grao((W_, H_), 3, 5)[..., None])


def boca_aberta(im, labio, desce, folga, dentro=(84, 24, 20), janela=None):
    """abre a boca da própria pintura: "labio" é a linha entre os lábios, da esquerda para a direita; a parte de baixo do rosto desce "desce" pontos no meio e nada nos cantos, e o movimento morre "folga" pontos abaixo. Devolve só o pedaço mudado, no mesmo palco. Usar parado, trocando de um quadro para o outro"""
    im = im.convert('RGBA'); w, h = im.size; xs = [p[0] for p in labio]; x0, x1 = min(xs), max(xs); a = num(im).astype('float32'); X0, X1 = max(0, int(x0 - 90)), min(w, int(x1 + 90)); r = a.copy(); m = np.zeros((h, w), 'float32')
    for x in range(X0, X1):
        u = (x - x0) / (x1 - x0); lb = float(np.interp(x, xs, [p[1] for p in labio])); k = max(0., math.sin(math.pi * min(1, max(0, u)))) ** .62; cant = .30 * math.exp(-((min(abs(u), abs(u - 1)) if 0 <= u <= 1 else max(-u, u - 1)) / .30) ** 2) if not 0 <= u <= 1 else 0
        ys = np.arange(int(lb), min(h, int(lb + folga)) + 1).astype('float32'); t = np.clip((ys - lb) / folga, 0, 1); g = 1 - t * t * (3 - 2 * t); forte = desce * (k * np.exp(-(t / .55) ** 2) + (1 - np.exp(-(t / .55) ** 2)) * (.86 * math.exp(-((u - .5) / .75) ** 4)) + cant * 0) * g; f_ = ys + forte; f_ = np.maximum.accumulate(f_); src = np.interp(ys, f_, ys); i0 = np.floor(src).astype(int).clip(0, h - 2); fr = (src - i0)[:, None]; yi = ys.astype(int); r[yi, x] = a[i0, x] * (1 - fr) + a[i0 + 1, x] * fr; vao = np.clip(f_[0] - ys, 0, 1.6) / 1.6
        if vao.max() > 0: pr = np.clip((ys - lb) / max(1, f_[0] - lb), 0, 1); c = np.array(dentro, 'float32')[None] * (.55 + .75 * pr)[:, None]; r[yi, x, :3] = r[yi, x, :3] * (1 - vao[:, None]) + c * vao[:, None]
        m[yi, x] = 1
    r[..., :3] = np.where((m > 0)[..., None], r[..., :3], a[..., :3]); lado = np.clip(np.minimum(np.arange(w) - X0, X1 - np.arange(w)) / 24, 0, 1); q = img(r[..., :3]).convert('RGBA'); q.putalpha(img(nd.gaussian_filter(m, .6) * lado[None] * r[..., 3])); return q
