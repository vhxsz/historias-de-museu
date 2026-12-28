"""Dá vida a uma imagem parada: câmera com profundidade (quem está na frente anda mais que o fundo), luz de vela que oscila, vapor, fumaça, brasas e poeira.

No montagem.json, um plano com "quadro" aceita, além de zoom, foco e curva:
  "fundo": 0.05              quanto a frente cresce além do fundo até o fim do plano (0 desliga; negativo começa perto e se afasta)
  "lado": 10                 a frente desliza esses pixels em relação ao fundo (travelling)
  "chao": [0.50, 0.66]       faixa da altura onde o fundo vira mesa ou chão; dali para baixo tudo anda junto com quem está na frente
  "chama": 1                 oscilação da luz quente (0 desliga)
  "vapor": [[x, y, tam]]     vapor subindo daquele ponto da imagem (0 a 1), tam 1 = xícara em plano médio; aceita 4º número = força
  "poeira": 1                partículas na luz
  "brasas": 1                fagulhas subindo (fogo)
  "fumaca": [[x, y, tam]]    fumaça escura e larga
  "mexe": [{"x": .47, "y": .3, "r": .25, "gira": 3, "de": .1, "ate": .4}]      move só um pedaço da imagem (cabeça, mão, olho), com borda macia: "gira" em graus, "dx" e "dy" em fração da largura, "incha" .06 = 6% maior.
                             "de"/"ate" dizem quando o gesto acontece dentro do plano (0 a 1) e ele fica; "volta": 1 faz ir e voltar; "seno": .5 repete meio ciclo por segundo
                             "fala": 1 no lugar de "de"/"ate": o pedaço acompanha o volume da narração. {"boca": [[x1, y1], [x2, y2]], "abre": .012, "r": .1, "fala": 1} abre a boca pintada na linha entre os dois cantos
  "bonecos": [{"peca": "palheta", "x": [.2, .5], "y": 1.05, "tam": [.8, .82]}]      recortes (quadros/pecas/<id>.png) andando por cima do quadro, como teatro de papel. Números sozinhos ficam parados, pares vão de um ao outro.
                             "x" e "y" em fração da tela, no ponto "pivo" da peça (padrão [.5, 1], o pé); "tam" é a altura da peça em fração da tela; "gira" em graus; "de"/"ate" quando anda; "some": 1 só aparece a partir do "de"
                             "anda": [passos por segundo, altura, graus]  ·  "balanca": [graus no começo, graus no fim, vezes por segundo]  ·  "sombra": 0 a 1  ·  "alfa": 0 a 1, transparência (fumaça que some)  ·  "luz": brilho  ·  "mexe": gestos dentro da peça  ·  "salta": 1 chega com um pulinho
  "cheiro": [{"pontos": [[.8, .7], [.7, .5], [.66, .38]], "de": 0, "ate": .5, "larg": .03}]      fita de aroma de desenho animado, em fração da tela: sai do primeiro ponto, serpenteia e entra no último (o nariz)
                             "cheia": 1 já começa inteira · "entra": .5 (padrão 1) quanto afina na chegada · "forca": 0 a 1 · "atras": 1 passa por trás dos bonecos · "cor": [1, .95, .84]
  "camera": {"t": [0, 1], "x": [.5, .7], "y": [.5, .4], "z": [1, 1.8]}      passeia pelo palco: centro e aproximação valem para bonecos e água, e só em parte para o fundo ("prof": .4). Boneco com "prof": 1.2 está mais perto da câmera e anda mais
  pontos-chave               em boneco e câmera, qualquer número pode ser {"t": [0, .3, 1], "v": [0, 10, 45]}, com "curva": "reta", "chega" (freia no fim) ou "mola" (passa e volta)
  dentro de "bonecos"        {"agua": {"sai": [x, y], "cai": [x, y], "de": .2, "ate": .8, "larg": .011}} fio de água que entorta o que está atrás e respinga ("cheia": 1 já começa caindo); {"pingos": {"sai", "cai", "vezes": [.2, .6], "tam": .01}} gota por gota.
                             Os dois são desenhados na ordem da lista. Boneco com "desfoca": 6 fica fora de foco
  "rota": [{"pontos": [[x, y], ...], "de": 0, "ate": .9}]      caminho tracejado que se desenha sobre o mapa (frações da pintura); boneco com "na_rota": 1 viaja na ponta
  "mexe": [{"mar": .62, "forca": .006, "fora": [[x, y, r]]}]      a pintura se mexe como água da altura .62 para baixo; "ate" é onde a água acaba, "fora" protege barcos e gente
  dentro de "bonecos"        "preso": 1 gruda a peça na pintura: "x" e "y" viram fração do quadro e "tam" fração da altura dele, e ela acompanha o zoom · {"vapor": [x, y, tam, força]} vapor na frente das peças, em fração da tela ("preso": 1 também vale)
  "embaca": 6                desfoca o quadro de trás, para o boneco saltar aos olhos
  "clareia": 1.4             abre as sombras de pintura escura, para ler no celular no sol
  "cheiro": [{"pontos": [[x,y],...], "de": 0, "ate": .5, "larg": .03}]   fita de aroma que passa pelos pontos (0 a 1 da tela); "cheia": 1 já começa inteira, "atras": 1 passa por trás dos bonecos
A separação da frente vem do Vision do macOS (frente.swift) e fica guardada em quadros/<id>.frente.png.
"""
import pathlib, subprocess
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageFilter
W, H, FPS = 1080, 1920, 24
torch.set_num_threads(2)


def achar(P, i): return next((a for a in (P / f'quadros/{i}.png', P / f'quadros/{i}.webp') if a.exists()), P / f'quadros/{i}.webp')


def mascara(P, i):
    import fcntl
    m = P / f'quadros/{i}.frente.png'; o = achar(P, i)
    if m.exists() and m.stat().st_mtime >= o.stat().st_mtime: return m
    from casa import CASA, programa; prog = programa('frente')
    with open(CASA / 'frente.fila', 'w') as t:
        fcntl.flock(t, fcntl.LOCK_EX)
        if not m.exists() or m.stat().st_mtime < o.stat().st_mtime: subprocess.run([str(prog), str(o), str(m), '1080'], check=True, capture_output=True)
    return m


def tampar(im, m):
    """fundo sem quem está na frente: preenche o buraco com as cores em volta, da escala fina para a grossa"""
    a = torch.from_numpy(np.asarray(im, 'float32') / 255).permute(2, 0, 1)[None]; w = 1 - F.max_pool2d(torch.from_numpy(np.asarray(m, 'float32') / 255)[None, None], 13, 1, 6); w = (w > .5).float(); nivel = [(a * w, w)]
    while min(nivel[-1][0].shape[-2:]) > 8: c, p = nivel[-1]; nivel.append((F.avg_pool2d(c, 2, ceil_mode=True), F.avg_pool2d(p, 2, ceil_mode=True)))
    c, p = nivel[-1]; r = c / p.clamp(min=1e-4)
    for c, p in nivel[-2::-1]: r = F.interpolate(r, size=c.shape[-2:], mode='bilinear', align_corners=False); q = p.clamp(0, 1); r = torch.where(q > .02, c / p.clamp(min=1e-4), r) * q + r * (1 - q)
    return r[0]


def ruido(sem, n=512, b=1.7):
    """textura que emenda nas bordas, macia como fumaça"""
    r = np.random.default_rng(sem); f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None] ** 2; f[0, 0] = 1; x = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) / f ** (b / 2) * (f < .02)).real; x = (x - x.mean()) / x.std(); return torch.from_numpy(x.astype('float32'))[None, None]


def pontos(q, u):
    """valor com pontos-chave no tempo: {"t": [0, .3, 1], "v": [0, 10, 45]}"""
    t, v, c = q.get('t', [0, 1]), q['v'], q.get('curva')
    if u <= t[0]: return v[0]
    for a, b, x, y in zip(t, t[1:], v, v[1:]):
        if u < b: k = (u - a) / max(b - a, 1e-4); return x + (y - x) * (k if c == 'reta' else 1 - (1 - k) ** 3 if c == 'chega' else 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2 if c == 'mola' else k * k * (3 - 2 * k))
    return v[-1]


def pega(tex, x, y):      # amostra com repetição
    n = tex.shape[-1]; gx, gy = (x % n) / n * 2 - 1, (y % n) / n * 2 - 1; return F.grid_sample(F.pad(tex, (1, 1, 1, 1), mode='circular'), torch.stack([gx * n / (n + 2), gy * n / (n + 2)], -1)[None], mode='bilinear', align_corners=False)[0, 0]


class Foto:
    def __init__(s, P, p):
        s.p = p; s.P, s.pecas, s.som = P, {}, None; im = Image.open(achar(P, p['quadro'])).convert('RGB'); im = im.filter(ImageFilter.GaussianBlur(p['embaca'])) if p.get('embaca') else im; s.w, s.h = im.size; s.rgb = torch.from_numpy((np.asarray(im, 'float32') / 255) ** (1 / p.get('clareia', 1))).permute(2, 0, 1); s.k = p.get('fundo', .045); s.lado = p.get('lado', 0); s.frente = None
        if s.k or s.lado:
            m = Image.open(mascara(P, p['quadro'])).convert('L').resize(im.size, Image.BICUBIC); q = np.asarray(m, 'float32') / 255
            if q.mean() > .004: s.fundo = tampar(im, m); s.frente = torch.cat([s.rgb, torch.from_numpy(np.clip((np.asarray(m.filter(ImageFilter.GaussianBlur(1.6)), 'float32') / 255 - .12) / .76, 0, 1))[None]])
            ys, xs = np.nonzero(q > .5); s.c = (float(xs.mean()) / s.w, float(np.percentile(ys, 70)) / s.h) if len(xs) else (.5, .6)
        y, x = torch.meshgrid(torch.arange(H, dtype=torch.float32), torch.arange(W, dtype=torch.float32), indexing='ij'); s.x, s.y = x, y; s.sem = p.get('semente', abs(hash(p['quadro'])) % 997); r = np.random.default_rng(s.sem); s.fase = r.uniform(0, 6.28, 6); s.t1, s.t2 = None, None

    def cam(s, u):
        z0, z1 = s.p.get('zoom', [1.0, 1.05]); f = s.p.get('foco', [.5, .45]); c0, c1 = f if isinstance(f[0], list) else (f, f); z = z0 + (z1 - z0) * u; px, py, pz = s.palco(u); d = s.p.get('prof', .4); e = max(W / s.w, H / s.h) * z * (1 + (pz - 1) * d); vw, vh = W / e, H / e
        return e, float(np.clip((c0[0] + (c1[0] - c0[0]) * u) * s.w + (px - .5) * W * d / e, vw / 2, s.w - vw / 2)), float(np.clip((c0[1] + (c1[1] - c0[1]) * u) * s.h + (py - .5) * H * d / e, vh / 2, s.h - vh / 2))

    def palco(s, u):
        c = s.p.get('camera')
        if not c: return .5, .5, 1.
        f = lambda n, d: pontos({'t': c.get('t', [0, 1]), 'v': c[n], 'curva': c.get('curva')}, u) if isinstance(c.get(n), list) else c.get(n, d)
        return f('x', .5), f('y', .5), f('z', 1.)

    def ponto(s, x, y, u, d=1.):
        """lugar no palco -> lugar na tela (frações) e aproximação ali"""
        cx, cy, z = s.palco(u); z = 1 + (z - 1) * d; return (x - .5 - (cx - .5) * d) * z + .5, (y - .5 - (cy - .5) * d) * z + .5, z

    def amostra(s, tex, xs, ys): return F.grid_sample(tex[None], torch.stack([(xs + .5) / s.w * 2 - 1, (ys + .5) / s.h * 2 - 1], -1)[None], mode='bicubic', padding_mode='border', align_corners=False)[0]

    def mexer(s, x, y, u, t, lista=None, w0=None, h0=None):
        """desloca de onde cada ponto é lido: gesto de fantoche, com a força caindo macia até a borda do círculo"""
        w0, h0 = w0 or s.w, h0 or s.h
        for m in (s.p.get('mexe', []) if lista is None else lista):
            if 'mar' in m:                 # água pintada: a mesma tinta, empurrada por ondas que crescem para perto de quem olha
                p1, p2 = s.texturas(); g = ((y / h0 - m['mar']) / (1 - m['mar'])).clamp(0, 1); q = .22 + g; w = (g / m.get('borda', .06)).clamp(0, 1); w = w * w * (3 - 2 * w); v = m.get('vel', 1); esc = w0 / 1080; w = w * ((m['ate'] - y / h0) / .03).clamp(0, 1) if 'ate' in m else w
                for a, b, r in m.get('fora', []): w = w * ((((x - a * w0) ** 2 + (y - b * h0) ** 2).sqrt() / (r * w0) - 1) / .35).clamp(0, 1)
                n1, n2 = pega(p1, x / esc * .30 / q + 14 * t * v, y / esc * 1.0 / q - 26 * t * v), pega(p2, x / esc * .52 / q - 19 * t * v, y / esc * 1.5 / q + 17 * t * v); A = m.get('forca', .006) * w0 * q * w; x, y = x + A * n1, y + A * .6 * n2; continue
            if m.get('fala'): k = s.volume(t) * m['fala']
            elif 'seno' in m: k = float(np.sin(6.2832 * m['seno'] * t + m.get('fase', 0)))
            else:
                a, b = m.get('de', 0), m.get('ate', .3); k = float(np.clip((u - a) / max(b - a, 1e-3), 0, 1)); k = float(np.sin(np.pi * k)) if m.get('volta') else k * k * (3 - 2 * k)
            if m.get('boca'):              # queixo de boneco: tudo abaixo da linha dos lábios desce, e a boca abre no meio
                (ax, ay), (bx, by) = [(a * w0, b * h0) for a, b in m['boca']]; mx, my, c = (ax + bx) / 2, (ay + by) / 2, max(1e-6, np.hypot(bx - ax, by - ay)); tx, ty = (bx - ax) / c, (by - ay) / c; nx, ny = -ty, tx; l, d = (x - mx) * tx + (y - my) * ty, (x - mx) * nx + (y - my) * ny
                D = m.get('abre', .012) * w0; S = max(D * 1.7, m.get('macio', .012) * w0); R = m.get('r', c / w0) * w0; b = (d / S).clamp(0, 1); f = (1 - (l / R) ** 2 - (d.clamp(0) / (R * 1.35)) ** 2).clamp(0, 1); D = D * k * b * b * (3 - 2 * b) * f * f * (3 - 2 * f); x, y = x - nx * D, y - ny * D; continue
            cx, cy, r = m['x'] * w0, m['y'] * h0, m['r'] * w0; dx, dy = x - cx, (y - cy) / m.get('alto', 1); w = (1 - (dx * dx + dy * dy) / (r * r)).clamp(0, 1); w = w * w * (3 - 2 * w); dy = y - cy; e = 1 + m.get('incha', 0) * k * w; g = -np.radians(m.get('gira', 0)) * k * w
            c, q = torch.cos(g), torch.sin(g); dx, dy = dx - m.get('dx', 0) * w0 * k * w, dy - m.get('dy', 0) * w0 * k * w; x, y = cx + (dx * c - dy * q) / e, cy + (dx * q + dy * c) / e
        return x, y

    def volume(s, t):
        """força da narração naquele instante, de 0 a 1, para o queixo acompanhar a voz"""
        if s.som is None:
            arq = s.P / 'voz/voz.wav'; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(arq), '-f', 'f32le', '-ac', '1', '-ar', '12000', '-'], capture_output=True).stdout if arq.exists() else b''; y = np.frombuffer(b, 'float32'); n = 500
            r = np.sqrt(np.mean(y[:len(y) // n * n].reshape(-1, n) ** 2, 1)) if len(y) > n else np.zeros(2); r = np.clip(r / (np.percentile(r, 92) + 1e-6), 0, 1.15); s.som = np.convolve(np.pad(r, 2, mode='edge'), [.12, .23, .3, .23, .12], 'valid')
        return float(np.interp(t * 24, np.arange(len(s.som)), s.som))

    def peca(s, nome, foco=0, alt=1e9):
        """recorte pronto para desenhar; "foco" borra e "alt" (altura na tela) escolhe a versão reduzida, sem serrilhado"""
        if nome not in s.pecas:
            a = np.asarray(Image.open(s.P / f'quadros/pecas/{nome}.png').convert('RGBA'), 'float32') / 255; a = a.copy(); a[..., :3] *= a[..., 3:]; s.pecas[nome] = torch.from_numpy(a).permute(2, 0, 1)
        g = s.pecas[nome]; n = max(0, int(np.log2(max(1., g.shape[1] / max(alt, 1.)) * 1.12))); chave = (nome, round(foco, 1), n)
        if chave not in s.pecas:
            for _ in range(n): g = F.avg_pool2d(g[None], 2, ceil_mode=True, count_include_pad=False)[0]
            if foco: r = foco * g.shape[1] / max(alt, 1.); m = int(3 * r) + 1; x = torch.exp(-torch.arange(-m, m + 1.) ** 2 / (2 * r * r + 1e-6)); x = x / x.sum(); g = F.conv2d(F.conv2d(F.pad(g[:, None], (m, m, 0, 0)), x[None, None, None]), x[None, None, :, None], padding=(m, 0))[:, 0]
            q = F.interpolate(g[None, 3:], scale_factor=.125, mode='area'); q = F.avg_pool2d(F.pad(q, (6,) * 4), 7, 1, 3)[0]; s.pecas[chave] = (g, q)
        return s.pecas[chave]

    def bonecos(s, im, u, t):
        """recortes por cima do quadro: posição, giro, passo e balanço, com sombra"""
        for v in s.p.get('bonecos', []):
            if 'agua' in v: im = s.agua(im, u, t, v['agua']); continue
            if 'pingos' in v: im = s.pingos(im, u, t, v['pingos']); continue
            if 'vapor' in v:
                if not (v.get('de', 0) <= u <= v.get('ate', 9)): continue
                q = [pontos(z, u) if isinstance(z, dict) else z for z in v['vapor']]; X, Y, zc = (*s.pos(q[0], q[1]), s.ez * s.w / W) if v.get('preso') else (lambda r: (r[0] * W, r[1] * H, r[2]))(s.ponto(q[0], q[1], u)); im = s.vapor(im, t, q, zc, (X, Y)); continue
            a, b = v.get('de', 0), v.get('ate', 1)
            if u > v.get('fim', 9): continue
            if v.get('some') and u < a: continue
            k = float(np.clip((u - a) / max(b - a, 1e-3), 0, 1)); k = 1 - (1 - k) ** 3 if v.get('curva') == 'chega' else k if v.get('curva') == 'reta' else k * k * (3 - 2 * k)
            if v.get('salta'): k = 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2 if k < 1 else 1
            va = lambda n, d: (lambda q: pontos(q, u) if isinstance(q, dict) else q[0] + (q[1] - q[0]) * k if isinstance(q, list) else q)(v.get(n, d)); X, Y, zc = s.ponto(va('x', .5), va('y', 1.0), u, v.get('prof', 1)); X, Y = s.ponta if v.get('na_rota') else (X * W, Y * H); tam, g = va('tam', .7) * H * zc, va('gira', 0)
            if v.get('preso'): (X, Y), tam = s.pos(va('x', .5), va('y', .5)), va('tam', .1) * s.h * s.ez
            if tam < 3: continue
            if v.get('anda'): hz, alt, gr = v['anda']; Y -= abs(np.sin(np.pi * hz * t)) * alt * H * zc; g += gr * np.sin(np.pi * hz * t)
            if v.get('balanca'): g0, g1, hz = v['balanca']; g += (g0 + (g1 - g0) * k) * np.sin(6.2832 * hz * t + v.get('fase', 0))
            P, sb = s.peca(v['peca'], v.get('desfoca', 0), tam); _, h, w = P.shape; e = tam / h; px, py = v.get('pivo', [.5, 1.0]); c, q = float(np.cos(np.radians(g))), float(np.sin(np.radians(g))); esp = -1 if v.get('espelho') else 1
            can = [((x - px) * w * e * esp, (y - py) * h * e) for x in (0, 1) for y in (0, 1)]; xs = [X + x * c - y * q for x, y in can]; ys = [Y + x * q + y * c for x, y in can]; f = 40
            x0, x1, y0, y1 = max(0, int(min(xs)) - f), min(W, int(max(xs)) + f), max(0, int(min(ys)) - f), min(H, int(max(ys)) + f)
            if x1 - x0 < 4 or y1 - y0 < 4: continue
            gx, gy = s.x[y0:y1, x0:x1], s.y[y0:y1, x0:x1]
            def ler(tex, ox, oy, mexe=True):
                dx, dy = gx - X - ox, gy - Y - oy; a_, b_ = px * w + (dx * c + dy * q) / e * esp, py * h + (-dx * q + dy * c) / e
                if mexe and v.get('mexe'): a_, b_ = s.mexer(a_, b_, u, t, v['mexe'], w, h)
                return F.grid_sample(tex[None], torch.stack([(a_ + .5) / w * 2 - 1, (b_ + .5) / h * 2 - 1], -1)[None], mode='bicubic' if tex.shape[0] == 4 else 'bilinear', padding_mode='zeros', align_corners=False)[0]
            r = im[:, y0:y1, x0:x1]; som = v.get('sombra', .45); alfa = float(va('alfa', 1))
            if som: r = r * (1 - som * alfa * ler(sb, 16, 26, False).clamp(0, 1))
            z = ler(P, 0, 0); al = z[3:].clamp(0, 1) * alfa; im = im.clone(); im[:, y0:y1, x0:x1] = r * (1 - al) + (z[:3] * (torch.tensor(v['luz'])[:, None, None] if isinstance(v.get('luz'), list) else v.get('luz', 1))).clamp(0, 1) * alfa * al.sign().clamp(0, 1)
        return im

    def quadro(s, u, t):
        """u = 0 a 1 dentro do plano; t = segundos no vídeo"""
        e, cx, cy = s.cam(u); s.ez = e; xs, ys = cx + (s.x - W / 2) / e, cy + (s.y - H / 2) / e; g = 1.0
        if s.frente is not None:
            k = abs(s.k); g = 1 + (k * u if s.k > 0 else k * (1 - u)) + .006; ds = s.lado * (u - .5) / e; ax, ay = s.c[0] * s.w, s.c[1] * s.h; a, b = s.p.get('chao', [.50, .66]); d = ((ys / s.h - a) / (b - a)).clamp(0, 1); d = d * d * (3 - 2 * d); gf = 1 + (g - 1) * d
            fx, fy = ax + (xs - ax) / gf - ds * d, ay + (ys - ay) / gf; im = s.amostra(s.fundo, fx, fy); fr = s.amostra(s.frente, *s.mexer(ax + (xs - ax) / g - ds, ay + (ys - ay) / g, u, t)); al = fr[3:].clamp(0, 1); im = im * (1 - al) + fr[:3] * al
            s.pos = lambda px, py: ((ax + (px * s.w - ax + ds) * g - cx) * e + W / 2, (ay + (py * s.h - ay) * g - cy) * e + H / 2)
        else: im = s.amostra(s.rgb, *s.mexer(xs, ys, u, t)); s.pos = lambda px, py: ((px * s.w - cx) * e + W / 2, (py * s.h - cy) * e + H / 2)
        im = im.clamp(0, 1); esc = e * s.w / W
        ch = s.p.get('chama', 1)
        if ch:                            # vela: a luz quente respira, sem piscar
            f = s.fase; n = .5 * np.sin(8.1 * t + f[0]) + .32 * np.sin(13.7 * t + f[1]) + .28 * np.sin(4.3 * t + f[2]) + .18 * np.sin(23.1 * t + f[3]); q = F.interpolate(im[None], scale_factor=.125, mode='area'); quente = ((q[:, :1] - q[:, 2:]) * 1.6 + (q.mean(1, True) - .35)).clamp(0, 1); quente = F.avg_pool2d(F.pad(quente, (12,) * 4, mode='replicate'), 25, 1); quente = F.interpolate(quente, size=(H, W), mode='bilinear', align_corners=False)[0]; im = im * (1 + ch * n * (.012 + .16 * quente))
        for v in s.p.get('rota', []): im = s.rota(im, u, v)
        for v in s.p.get('vapor', []): im = s.vapor(im, t, v, esc)
        for v in s.p.get('fumaca', []): im = s.fumo(im, t, v, esc)
        for v in s.p.get('cheiro', []): im = s.cheiro(im, u, t, v) if v.get('atras') else im
        if s.p.get('bonecos'): im = s.bonecos(im, u, t)
        for v in s.p.get('cheiro', []): im = im if v.get('atras') else s.cheiro(im, u, t, v)
        if s.p.get('poeira'): im = s.pontos(im, t, s.p['poeira'])
        if s.p.get('brasas'): im = s.fagulhas(im, t, s.p['brasas'])
        return Image.fromarray((im.clamp(0, 1).permute(1, 2, 0).numpy() * 255 + .5).astype('uint8'))

    def texturas(s):
        if s.t1 is None: s.t1, s.t2 = ruido(s.sem + 1), ruido(s.sem + 2)
        return s.t1, s.t2

    def cheiro(s, im, u, t, v):
        """fita de aroma: a curva passa pelos pontos, ondula com o tempo e aparece da origem até o nariz"""
        q = np.array(v['pontos'], 'float32') * [W, H]; n = len(q); g = np.concatenate([2 * q[:1] - q[1:2], q, 2 * q[-1:] - q[-2:-1]]); m = 150; f = np.linspace(0, n - 1 - 1e-4, m); i = f.astype(int); r = (f - i)[:, None]; a, b, c, d = g[i], g[i + 1], g[i + 2], g[i + 3]
        p = .5 * (2 * b + (c - a) * r + (2 * a - 5 * b + 4 * c - d) * r * r + (3 * b - 3 * c + d - a) * r ** 3); tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-6; nor = np.stack([-tg[:, 1], tg[:, 0]], 1); pos = np.linspace(0, 1, m); lg = v.get('larg', .03) * H
        solto = np.sin(np.pi * np.clip(pos * .94 + .03, 0, 1)) ** .7; p = p + nor * (solto * lg * (.75 * np.sin(9.5 * pos - 3.4 * t + s.fase[0]) + .35 * np.sin(17 * pos - 5.1 * t + s.fase[1])))[:, None]
        w = lg * (.34 + .95 * np.sin(np.pi * np.clip(pos * .86 + .07, 0, 1)) ** .8) * np.clip((1 - pos) / (.16 * v.get('entra', 1)) + .10, .10, 1); k = 4
        fim = 1.0 if v.get('cheia') else float(np.clip((u - v.get('de', 0)) / max(v.get('ate', .5) - v.get('de', 0), 1e-3), 0, 1)) * 1.12; mostra = np.clip((fim - pos) / .10, 0, 1) * np.clip(pos / .05 + .25, 0, 1)
        T = lambda z: torch.from_numpy(np.asarray(z, 'float32')); x, y = (s.x[::k, ::k] + k / 2)[None], (s.y[::k, ::k] + k / 2)[None]
        def fio(fase, afasta, grossura):          # um fio de vapor: soma de manchas macias ao longo da curva, sem emenda
            c = p + nor * (w * afasta * np.sin(8.5 * pos - 2.6 * t + fase))[:, None]; e = w * grossura; dist = (x - T(c[:, 0])[:, None, None]) ** 2 + (y - T(c[:, 1])[:, None, None]) ** 2
            return (torch.exp(-dist / T(e * e)[:, None, None]) * T(mostra)[:, None, None]).amax(0)
        a1, a2, larga = fio(0., .62, .46), fio(3.14, .62, .46), fio(0., 0., 1.5); tx, _ = s.texturas(); nu = pega(tx, x[0] * .55, y[0] * .55 + t * 60)
        corpo = ((a1 + a2 - a1 * a2) * (.86 + .14 * nu) + .16 * larga).clamp(0, 1) * v.get('forca', .95); sobe = lambda z: F.interpolate(z[None, None], size=(H, W), mode='bicubic', align_corners=False)[0].clamp(0, 1); al = sobe(corpo)
        return im * (1 - .42 * sobe(larga)) * (1 - al) + torch.tensor(v.get('cor', [1., .95, .84]))[:, None, None] * al

    def rota(s, im, u, v):
        """caminho tracejado que se desenha sobre o mapa; a peça "peca" viaja na ponta"""
        from PIL import ImageDraw
        q = np.array(v['pontos'], 'float32'); n = len(q); g = np.concatenate([2 * q[:1] - q[1:2], q, 2 * q[-1:] - q[-2:-1]]); f = np.linspace(0, n - 1 - 1e-4, 400); i = f.astype(int); r = (f - i)[:, None]; a, b, c, d = g[i], g[i + 1], g[i + 2], g[i + 3]; p = .5 * (2 * b + (c - a) * r + (2 * a - 5 * b + 4 * c - d) * r * r + (3 * b - 3 * c + d - a) * r ** 3); p = np.array([s.pos(*z) for z in p]); comp = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); k = float(np.clip((u - v.get('de', 0)) / max(v.get('ate', 1) - v.get('de', 0), 1e-3), 0, 1)); k = k * k * (3 - 2 * k); fim = k * comp[-1]; gr = v.get('grosso', 9)
        m = Image.new('L', (W, H), 0); D = ImageDraw.Draw(m); passo = v.get('passo', 44); L = lambda z: (float(np.interp(z, comp, p[:, 0])), float(np.interp(z, comp, p[:, 1])))
        for z in np.arange(0, fim, passo): e = min(fim, z + passo * .58); w = [L(o) for o in np.linspace(z, e, 5)]; D.line(w, fill=255, width=gr, joint='curve'); [D.ellipse((o[0] - gr / 2, o[1] - gr / 2, o[0] + gr / 2, o[1] + gr / 2), fill=255) for o in (w[0], w[-1])]
        al = torch.from_numpy(np.asarray(m.filter(ImageFilter.GaussianBlur(1.1)), 'float32') / 255)[None]; im = im * (1 - al * .92) + torch.tensor(v.get('cor', [.72, .10, .06]))[:, None, None] * al * .92; s.ponta = L(fim); return im

    def respingo(s, im, x, y, t, z, n, vida, sem, forca=1.):
        """gotinhas que saltam de onde a água bate"""
        r = np.random.default_rng(sem); im = im.clone() if n else im
        for _ in range(n):
            f, vx, vy, rd = r.uniform(0, 1), r.normal(0, 150), r.uniform(150, 430), r.uniform(1.8, 5.4); a = (t / vida + f) % 1 if forca == 1. else t / vida
            if not 0 <= a < 1: continue
            tt = a * vida; s.gota(im, x + vx * z * tt, y - vy * z * tt + 1150 * z * tt * tt, rd * z * (1 - .45 * a), 1 - a ** 3)
        return im

    def gota(s, im, cx, cy, r, al=1., ponta=0.):
        """uma gota: vê-se o fundo de cabeça para baixo dentro dela, com um ponto de luz"""
        m = int(r * (1.6 + ponta)) + 3; x0, x1, y0, y1 = max(0, int(cx) - m), min(W, int(cx) + m), max(0, int(cy) - m), min(H, int(cy) + m)
        if x1 - x0 < 3 or y1 - y0 < 3: return
        dx, dy = (s.x[y0:y1, x0:x1] - cx) / r, (s.y[y0:y1, x0:x1] - cy) / r; sobe = (-dy).clamp(0); d = ((dx * (1 + ponta * sobe * .9)) ** 2 + (dy / (1 + ponta * (dy < 0))) ** 2).sqrt(); a = ((1 - d) * r / 1.3 + .5).clamp(0, 1) * al; q = im[:, y0:y1, x0:x1]; h, w = q.shape[1:]
        f = F.grid_sample(q[None], torch.stack([(cx - x0 - dx * r * .9) / w * 2 - 1, (cy - y0 - dy * r * .9) / h * 2 - 1], -1)[None], mode='bilinear', padding_mode='border', align_corners=False)[0]; luz = .45 + .55 * float(q.mean())
        f = f * (.86 - .30 * d.clamp(0, 1) ** 3) + .05 + torch.exp(-((dx + .34) ** 2 + (dy + .30) ** 2) / .045) * .95 * luz + torch.exp(-((d - .78) / .16) ** 2) * (dx * .55 + dy * .75).clamp(0, 1) * .55 * luz; im[:, y0:y1, x0:x1] = q * (1 - a) + f.clamp(0, 1) * a

    def agua(s, im, u, t, v):
        """fio de água: cai em curva, afina, entorta o que está atrás, brilha e respinga onde bate"""
        dur = (s.p['q1'] - s.p['q0']) / FPS if 'q1' in s.p else 1.5; ax, ay, z = s.ponto(*[pontos(c, u) if isinstance(c, dict) else c for c in v['sai']], u); bx, by, _ = s.ponto(*v['cai'], u); ax, ay, bx, by = ax * W, ay * H, bx * W, by * H; lg = v.get('larg', .011) * H * z; qd = v.get('queda', .27)
        cab, cau = (u - v.get('de', 0)) * dur / qd + (9 if v.get('cheia') else 0), (u - v.get('ate', 9)) * dur / qd
        if cab <= 0 or cau >= 1: return im
        k = np.linspace(0, 1, 120); qx, qy = ax + (bx - ax) * k, ay + (by - ay) * (.18 * k + .82 * k * k); ty = np.gradient(qy) / (np.hypot(np.gradient(qx), np.gradient(qy)) + 1e-6); fi = k * qd - t
        lw = lg * (1.06 - .48 * k) * (.34 + .66 * np.clip(k * abs(by - ay) / (2.6 * lg), 0, 1) ** .6) * (1 + .13 * np.sin(46 * fi) + .09 * np.sin(83 * fi + 1.7) + .05 * np.sin(181 * fi)) * np.clip((cab - k) / .09, 0, 1) ** .5 * (np.clip((k - cau) / .35, 0, 1) ** .6 if cau > 0 else 1); f = int(lg * 2.4) + 24
        x0, x1, y0, y1 = max(0, int(min(ax, bx)) - f), min(W, int(max(ax, bx)) + f), max(0, int(ay)), min(H, int(by) + 1)
        if x1 - x0 < 6 or y1 - y0 < 6: return im
        lin = np.arange(y0, y1) + .5; C = lambda a: torch.from_numpy(np.interp(lin, qy, a).astype('float32'))[:, None]; cx, tyr, wr, K = C(qx), C(ty), C(lw).clamp(min=.01), C(k); gx, gy = s.x[y0:y1, x0:x1], s.y[y0:y1, x0:x1]; d = (gx - cx) * tyr; q = d / wr; al = ((wr - d.abs()) / 1.5 + .35).clamp(0, 1) * (wr > .6) * ((gy - ay) / (1.1 * lg)).clamp(0, 1); q = q.clamp(-1.2, 1.2)
        r = im[:, y0:y1, x0:x1]; h, w = r.shape[1:]; t1, t2 = s.texturas(); lon = (K * qd - t).expand_as(q); n1, n2 = pega(t1, q * 34 + 90, lon * 1500), pega(t2, q * 52 + 20, lon * 2300 + 77)
        ref = F.grid_sample(r[None], torch.stack([(cx - d * 1.5 + 5 * n1 - x0) / w * 2 - 1, (gy + 9 * n2 - y0) / h * 2 - 1], -1)[None], mode='bilinear', padding_mode='border', align_corners=False)[0]; luz = .50 + .55 * float(r.mean()); tinta = torch.tensor([.90, .97, 1.])[:, None, None]
        br = torch.exp(-((q + .36) / .21) ** 2) * (.52 + .34 * n1).clamp(0, 1.15) + .6 * torch.exp(-((q - .60) / .14) ** 2) * (.48 + .34 * n2).clamp(0, 1); bate = ((K - .86) / .14).clamp(0, 1) * .35
        c = (ref * (.88 - .34 * q ** 4) + .05 * tinta) * (1 - bate) + tinta * bate * luz + br * tinta * .92 * luz; im = im.clone(); im[:, y0:y1, x0:x1] = r * (1 - al) + c.clamp(0, 1) * al
        return s.respingo(im, bx, by, t, z, v.get('respinga', 16), .40, s.sem + 31) if cab > 1 and cau < .9 else im

    def pingos(s, im, u, t, v):
        """gota por gota: incha na borda, solta, cai e salta em gotinhas"""
        dur = (s.p['q1'] - s.p['q0']) / FPS if 'q1' in s.p else 1.5; ax, ay, z = s.ponto(*v['sai'], u); bx, by, _ = s.ponto(*v['cai'], u); r = v.get('tam', .010) * H * z; qd, inc = v.get('queda', .30), v.get('incha', .30); im = im.clone()
        for i, m in enumerate(v['vezes']):
            tt = (u - m) * dur
            if -inc < tt <= 0: a = (tt + inc) / inc; s.gota(im, ax * W, ay * H + r * .9 * a, r * a ** .7, 1, .55)
            elif 0 < tt <= qd: a = tt / qd; s.gota(im, (ax + (bx - ax) * a) * W, (ay + (by - ay) * a * a) * H + r * .9 * (1 - a), r, 1, .45 * (1 - a) + .1)
            elif tt > qd: im = s.respingo(im, bx * W, by * H, tt - qd, z, 9, .34, s.sem + 50 + i, .5)
        return im

    def vapor(s, im, t, v, esc, tela=None):
        a, b = s.texturas(); px, py = tela or s.pos(v[0], v[1]); tam = v[2] * esc; alt, larg = 430 * tam, 105 * tam; forca = v[3] if len(v) > 3 else 1
        x0, x1, y0, y1 = (int(max(0, min(m, q))) for q, m in ((px - larg * 2.4, W), (px + larg * 2.4, W), (py - alt, H), (py, H)))
        if x1 - x0 < 8 or y1 - y0 < 8: return im
        x, y = s.x[y0:y1, x0:x1], s.y[y0:y1, x0:x1]; h = (py - y) / alt; bal = (torch.sin(h * 5 - t * 1.5 + s.fase[0]) * 26 + torch.sin(h * 9 - t * 2.3 + s.fase[1]) * 11) * h * tam; dx = (x - px - bal) / (larg * (.42 + 1.25 * h)); forma = torch.exp(-dx ** 2 * 1.9) * (h / .10).clamp(0, 1) * (1 - h).clamp(0, 1) ** 1.35
        q = 1.25 / tam; n = pega(a, x * q + 20 * torch.sin(y * .012 + t), (y + t * 92 * tam) * q * .55) * .6 + pega(b, x * q * 1.9 + 60, (y + t * 138 * tam) * q * .95) * .4; al = (forma * (.34 + .42 * n).clamp(0, 1) * .62 * forca).clamp(0, .8); r = im[:, y0:y1, x0:x1]; cor = torch.tensor([.93, .90, .86])[:, None, None] * (.35 + .65 * r.mean()).clamp(max=1); im = im.clone(); im[:, y0:y1, x0:x1] = 1 - (1 - r) * (1 - al * cor); return im

    def fumo(s, im, t, v, esc):
        a, b = s.texturas(); px, py = s.pos(v[0], v[1]); tam = v[2] * esc; h = (py - s.y) / (1500 * tam); dx = (s.x - px - 260 * tam * h - 40 * torch.sin(h * 4 - t * .7)) / (150 * tam + 620 * tam * h.clamp(0)); forma = torch.exp(-dx ** 2 * 1.6) * (h / .06).clamp(0, 1) * (1.15 - h).clamp(0, 1); q = .42 / tam
        n = pega(a, s.x * q - t * 14, (s.y + t * 120 * tam) * q) * .6 + pega(b, s.x * q * 2.1, (s.y + t * 175 * tam) * q * 2) * .4; al = (forma * (.5 + .5 * n).clamp(0, 1) * .8 * (v[3] if len(v) > 3 else 1)).clamp(0, .85); return im * (1 - al) + torch.tensor([.20, .175, .16])[:, None, None] * al

    def pontos(s, im, t, forca):
        r = np.random.default_rng(s.sem + 5); luz = F.interpolate(F.interpolate(im[None], scale_factor=.05, mode='area'), size=(H, W), mode='bilinear', align_corners=False)[0].mean(0); im = im.clone()
        for _ in range(34):
            x, y, vx, vy, z, f = r.uniform(0, W), r.uniform(0, H), r.uniform(-9, 14), r.uniform(-16, 5), r.uniform(.6, 2.6), r.uniform(0, 6.28); x, y = int((x + vx * t * z + 12 * np.sin(t * .7 + f)) % W), int((y + vy * t * z) % H); a = int(2 + z * 2.2); x0, x1, y0, y1 = max(0, x - a), min(W, x + a + 1), max(0, y - a), min(H, y + a + 1)
            d = torch.exp(-((s.x[y0:y1, x0:x1] - x) ** 2 + (s.y[y0:y1, x0:x1] - y) ** 2) / (z * z * 1.1)); im[:, y0:y1, x0:x1] += d * float(luz[y, x]) * (.30 + .22 * np.sin(t * 1.9 + f)) * forca * torch.tensor([1., .93, .8])[:, None, None]
        return im

    def fagulhas(s, im, t, forca):
        r = np.random.default_rng(s.sem + 9); im = im.clone()
        for _ in range(46):
            x, vy, z, f, v = r.uniform(0, W), r.uniform(150, 420), r.uniform(.8, 2.4), r.uniform(0, 6.28), r.uniform(0, H); y = (v - vy * t) % (H * 1.1); x = int((x + 60 * np.sin(t * 1.4 + f) + 30 * t * z) % W); y = int(min(H - 1, y)); a = int(3 + z * 3); x0, x1, y0, y1 = max(0, x - a), min(W, x + a + 1), max(0, y - a), min(H, y + a + 1); br = (.55 + .45 * np.sin(t * 9 + f)) * min(1, y / 500 + .15) * forca
            d = torch.exp(-((s.x[y0:y1, x0:x1] - x) ** 2 / (z * z) + (s.y[y0:y1, x0:x1] - y) ** 2 / (z * z * 3))); im[:, y0:y1, x0:x1] += d * br * torch.tensor([1., .56, .18])[:, None, None]
        return im
