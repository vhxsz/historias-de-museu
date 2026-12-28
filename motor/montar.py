"""Montagem do motor de cinema: junta clipes e quadros no tempo da narração, com cor de filme, legenda palavra por palavra e título.

uso:  $M montar.py <pasta> [--planos p03,p04] [--quadro 1.25 ...]
M = <pasta da skill>/motor/m
      sem opção      monta tudo em saida/imagem.mov (sem som)
      --quadro T     só salva o quadro do segundo T em saida/q_T.jpg (rápido, para conferir)

montagem.json: "planos" na ordem. "em" diz quando o plano entra: "f05b" (começo da fala), "f05b:levavam" (na palavra), com
ajuste opcional "+0.10" / "-0.05". O corte cai 2 quadros antes da palavra, que é onde o olho espera.
"""
import hashlib, json, os, pathlib, re, subprocess, sys, unicodedata
import concurrent.futures as cf
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 24
AQUI = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
from casa import CASA, FONTE, programa
OURO, BRANCO = (247, 190, 76), (255, 252, 245)
XC, YC = 500, 1075            # centro da legenda: fora dos botões do TikTok, Reels e Shorts
ANTES = 2 / FPS


# ---------------------------------------------------------------- tempo
def puro(s):
    s = unicodedata.normalize('NFD', s); return re.sub(r'[^a-z0-9]', '', ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower())


def momento(T, em):
    if isinstance(em, (int, float)): return float(em)
    m = re.match(r'(\w+)(?::([^+\-]+))?([+-][\d.]+)?$', em)
    f = next(x for x in T['falas'] if x['id'] == m.group(1)); t = f['ini']
    if m.group(2):
        a, _, k = m.group(2).partition('#'); a = puro(a)         # "f18:um#2" = segunda vez que "um" aparece na fala; palavra exata vale mais que começo de palavra
        W = [p for p in f['palavras'] if puro(p['p']) == a] or [p for p in f['palavras'] if puro(p['p']).startswith(a)]; t = W[int(k or 1) - 1]['t']
    return t + float(m.group(3) or 0)


def encaixar(T, planos, cortes, ini):
    """faz a montagem servir para qualquer voz.
    "bate": [instante no clipe, "f05b:xícaras"] = a ação cai naquela palavra. Se faltar clipe antes dela, o plano entra um pouco depois.
    Se o plano pede mais tempo do que a cena tem, recua o começo e, em último caso, desacelera (quadros criados pelo lenta.swift)."""
    for volta in (0, 1):
        for i, p in enumerate(planos):
            if p.get('clipe') not in cortes: continue
            c = cortes[p['clipe']]; tem = 'bate' in p
            if volta == 0: p['_vel'] = p.get('vel', 1); p['_de'] = p.get('de', 0)
            no = p['bate'][0] + (c[p['n'] - 1] if 'n' in p else 0) if tem else p['_de'] + .05
            a0 = max([x for x in c if x <= no] or [0]); a1 = min([x for x in c if x > no] or [c[-1]]); a0 += .04 if a0 else 0; a1 += p.get('segura', -.03)          # "segura": segundos que o último quadro pode ficar parado (porta fechada, tela escura)
            alvo = momento(T, p['bate'][1]) if tem else 0; prox = lambda: ini[i + 1] if i + 1 < len(ini) else T['duracao']
            if tem and volta == 0 and no - (alvo - ini[i]) * p['_vel'] < a0: ini[i] = min(ini[i] + (a0 - no) / p['_vel'] + (alvo - ini[i]), ini[i] + .5, prox() - .5)
            if volta == 0: continue
            dur = prox() - ini[i]; vel = min(p['_vel'], (a1 - a0) / dur); de = no - (alvo - ini[i]) * vel if tem else p['_de']
            p['de'] = round(max(a0, min(de, a1 - dur * vel)), 3); p['vel'] = round(vel, 3) if vel < .985 or p['_vel'] != 1 else 1
            if tem: p['erro'] = round(ini[i] + (no - p['de']) / vel - alvo, 2)
            if vel < .7: print(f"AVISO plano {p['id']}: a cena tem {a1 - a0:.2f} s e o plano pede {dur:.2f} s; ficou a {vel:.0%} da velocidade")


def tabela(P):
    R, T, M = (json.loads((P / x).read_text()) for x in ('roteiro.json', 'voz/tempo.json', 'montagem.json'))
    if M.get('fim'):          # prévia: para antes do fim da narração e deixa de fora os planos que vêm depois
        T['duracao'] = momento(T, M['fim']); M['planos'] = [p for p in M['planos'] if momento(T, p['em']) - ANTES < T['duracao'] - .1]
    for p in M['planos']:     # plano com clipe e quadro: usa o clipe se já foi gerado; senão, a imagem parada com câmera
        if 'clipe' in p and 'quadro' in p:
            if (P / 'clipes' / f"{p['clipe']}.mp4").exists(): p.pop('quadro'); p['zoom'] = p.pop('zoom_clipe', [1.0, 1.04]); [p.pop(k, 0) for k in ('fundo', 'lado', 'vapor', 'poeira', 'brasas', 'fumaca')]
            else: [p.pop(k, 0) for k in ('clipe', 'n', 'bate', 'de', 'vel', 'segura', 'zoom_clipe')]
    arq = P / 'clipes/cortes.json'; cortes = json.loads(arq.read_text()) if arq.exists() else {}
    for p in M['planos']:     # "n": 3 = terceiro plano do clipe; "de" passa a contar do corte (ver_clipe.py grava os cortes)
        if 'n' not in p: continue
        c = cortes.get(p['clipe'])
        if not c or p['n'] >= len(c): raise SystemExit(f"plano {p['id']}: rode ver_clipe.py em clipes/{p['clipe']}.mp4 (cortes conhecidos: {len(c) - 1 if c else 0})")
        ini, fim = c[p['n'] - 1], c[p['n']]; p['de'] = round(ini + p.get('de', .08), 3)
    ini = [0.0 if i == 0 else max(0, momento(T, p['em']) - ANTES) for i, p in enumerate(M['planos'])]
    encaixar(T, M['planos'], cortes, ini)
    q = [round(t * FPS) for t in ini] + [round(T['duracao'] * FPS)]
    for i, p in enumerate(M['planos']):
        p['q0'], p['q1'] = q[i], q[i + 1]
        if p['q1'] - p['q0'] < 6: print(f"AVISO plano {p['id']} tem só {p['q1'] - p['q0']} quadros")
        if 'ate' in p and p['de'] + (p['q1'] - p['q0']) / FPS * p.get('vel', 1) > p['ate'] + .02: print(f"AVISO plano {p['id']}: passa {p['de'] + (p['q1'] - p['q0']) / FPS * p.get('vel', 1) - p['ate']:.2f} s do corte dentro do clipe")
    return R, T, M


FAIXA_ATE = 3.2          # segundos: a faixa do alto só existe na capa e nos primeiros quadros
def faixa_tarde(T, M):
    """planos e letreiros que ainda mostram faixa ou texto no alto depois da abertura"""
    r = [p['id'] for p in M['planos'] if p['q1'] / FPS > FAIXA_ATE and any(b.get('peca') in ('faixa', 'faixa1') and (b['y'] if isinstance(b['y'], (int, float)) else min(b['y']['v'])) < .28 for b in p.get('bonecos', []) if isinstance(b, dict))]
    return r + [c['linhas'][0][0][0] for c in M.get('cartelas', []) if c.get('linhas') and c['y'] < 480 and (momento(T, c['ate']) if c.get('ate') is not None else T['duracao']) > FAIXA_ATE]


# ---------------------------------------------------------------- texto
def fonte(px): return ImageFont.truetype(str(FONTE), px)


def carimbo(txt, px, cor, sombra=.8, entre=0):
    """texto com sombra macia, em RGBA; devolve (imagem, margem, largura, altura)"""
    f = fonte(px); m = int(px * .45); larg = int(f.getlength(txt) + entre * max(0, len(txt) - 1)); alt = int(px * 1.12)
    base = Image.new('L', (larg + 2 * m, alt + 2 * m), 0); d = ImageDraw.Draw(base)
    if entre:
        x = m
        for c in txt: d.text((x, m), c, font=f, fill=255); x += f.getlength(c) + entre
    else: d.text((m, m), txt, font=f, fill=255)
    s1 = base.filter(ImageFilter.GaussianBlur(px * .15)).point(lambda v: min(255, int(v * 1.9 * sombra))); s2 = base.filter(ImageFilter.GaussianBlur(px * .035)).point(lambda v: int(v * .75 * sombra))
    im = Image.new('RGBA', base.size, (0, 0, 0, 0)); im.paste((8, 6, 6, 255), (0, int(px * .03)), s1); im.alpha_composite(Image.merge('RGBA', [Image.new('L', base.size, 8)] * 3 + [s2]), (0, int(px * .04)) if False else (0, 0))
    im.alpha_composite(Image.merge('RGBA', [Image.new('L', base.size, c) for c in cor] + [base])); return im, m, larg, alt


def grupos(R, T, M):
    # "sem_legenda": "f01" tira a fala toda; "f25:palavra" para a legenda nessa palavra; "-f04:jurava" só começa a legenda nessa palavra
    # "f12:os..soldados" esconde só o pedaço do meio, que vira letreiro
    vao = [(x.split(':')[0], momento(T, x.split('..')[0]), momento(T, x.split(':')[0] + ':' + x.split('..')[1])) for x in M.get('sem_legenda', []) if '..' in x]; M = {**M, 'sem_legenda': [x for x in M.get('sem_legenda', []) if '..' not in x]}
    pular = {x for x in M.get('sem_legenda', []) if ':' not in x}; para = {x.split(':')[0]: momento(T, x) for x in M.get('sem_legenda', []) if ':' in x and x[0] != '-'}; desde = {x[1:].split(':')[0]: momento(T, x[1:]) for x in M.get('sem_legenda', []) if x[0] == '-'}; out = []; cortes = [p['q0'] / FPS for p in M['planos']]
    for fr, ft in zip(R['falas'], T['falas']):
        if fr['id'] in pular: continue
        tok = fr['fala'].split(); pal = ft['palavras']
        tem = [p['t'] for p in pal] if len(pal) == len(tok) else list(np.linspace(ft['ini'], ft['fim'], len(tok) + 1)[:-1])
        if len(pal) != len(tok): print('AVISO tempo estimado em', fr['id'], len(tok), len(pal))
        des = {puro(x) for x in fr.get('destaque', [])}; g = [[]]; cabe = lambda ks: sum(fonte(100).getlength(re.sub(r'[.,:;]+$', '', tok[k])) for k in ks) + fonte(100).getlength(' ') * .92 * (len(ks) - 1) <= 770      # cada legenda em uma linha só, sem palavra sozinha embaixo
        for j, w in enumerate(tok):
            u = g[-1]
            if u and (len(u) >= 3 or sum(len(tok[k]) + 1 for k in u) + len(w) > 18 or not cabe(u + [j]) or re.search(r'[.,!?:;…]$', tok[u[-1]])): g.append([j])
            else: u.append(j)
        # palavra curta sozinha no fim gruda no grupo anterior
        if len(g) > 1 and len(g[-1]) == 1 and len(tok[g[-1][0]]) <= 3 and not re.search(r'[.,!?:;…]$', tok[g[-2][-1]]) and cabe(g[-2] + g[-1]): g[-2] += g.pop()
        for u in g:
            lim = para.get(fr['id'], 1e9); u = [k for k in u if desde.get(fr['id'], 0) - .01 <= tem[k] < lim - .01 and not any(f == fr['id'] and x - .01 <= tem[k] < y - .01 for f, x, y in vao)]
            if not u: continue
            out.append({'pal': [(re.sub(r'[.,:;]+$', '', tok[k]), tem[k], puro(tok[k]) in des) for k in u], 'ini': tem[u[0]], 'fala_fim': min([ft['fim'], lim - .3] + [x - .3 for f, x, y in vao if f == fr['id'] and x > tem[u[0]]])})
    for i, x in enumerate(out):
        prox = out[i + 1]['ini'] if i + 1 < len(out) else 1e9
        x['fim'] = min([prox - .03, x['fala_fim'] + .28] + [c for c in cortes if c >= x['fala_fim'] - .12 and c > x['pal'][-1][1] + .15])   # some no corte, nunca vaza para o plano seguinte
        x['yc'] = next((p.get('legenda_y', YC) for p in M['planos'] if p['q0'] <= round(x['ini'] * FPS) + 1 < p['q1']), YC)      # "legenda_y": 1430 no plano desce a legenda quando há um rosto no meio da tela
    return out


class Legenda:
    def __init__(s, G, px=100): s.G, s.px, s.cache = G, px, {}

    def _monta(s, i):
        if i in s.cache: return s.cache[i]
        g = s.G[i]; px = s.px; esp = fonte(px).getlength(' ') * .92; linhas = [[]]; larg = 0
        for w, t, d in g['pal']:
            lw = fonte(px).getlength(w)
            if linhas[-1] and larg + esp + lw > 770: linhas.append([]); larg = 0
            linhas[-1].append((w, t, d, lw)); larg += (esp if larg else 0) + lw
        out = []; alt = int(px * .98); y = g.get('yc', YC) - alt * len(linhas) / 2
        for l in linhas:
            tot = sum(x[3] for x in l) + esp * (len(l) - 1); x0 = XC - tot / 2
            for w, t, d, lw in l:
                im, m, *_ = carimbo(w, px, OURO if d else BRANCO); out.append((im, x0 - m, y - m, t)); x0 += lw + esp
            y += alt
        s.cache[i] = out; return out

    def desenha(s, q, t):
        for i, g in enumerate(s.G):
            if g['ini'] - .03 <= t < g['fim']:
                for im, x, y, tw in s._monta(i):
                    a = t - tw + .03
                    if a < 0: continue
                    if a < .1:     # entra assentando, sem pular
                        k = 1 + .13 * (1 - a / .1) ** 2; w2, h2 = int(im.width * k), int(im.height * k); im2 = im.resize((w2, h2), Image.BICUBIC)
                        al = min(1, .45 + a / .07); im2.putalpha(im2.getchannel('A').point(lambda v: int(v * al))); q.alpha_composite(im2, (max(0, int(x - (w2 - im.width) / 2)), int(y - (h2 - im.height) / 2)))
                    else: q.alpha_composite(im, (max(0, int(round(x))), int(round(y))))


def cartela(linhas, x, y, alinha='esq', leading=.9):
    """linhas: [[(texto, px, cor), ...], ...] -> camada RGBA do tamanho do vídeo"""
    cam = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for l in linhas:
        px = max(p[1] for p in l); esp = [fonte(p[1]).getlength(' ') for p in l]; tot = sum(fonte(p[1]).getlength(p[0]) + (p[3] if len(p) > 3 else 0) * (len(p[0]) - 1) for p in l) + sum(esp[1:])
        cx = x if alinha == 'esq' else x - tot / 2
        for k, p in enumerate(l):
            en = p[3] if len(p) > 3 else 0; im, m, larg, _ = carimbo(p[0], p[1], p[2], 1.0, en); base = fonte(px).getmetrics()[0] - fonte(p[1]).getmetrics()[0]          # tamanhos diferentes na mesma linha: mesma base
            cam.alpha_composite(im, (max(0, int(cx - m)), int(y - m + base)))
            cx += larg + esp[k]
        y += px * leading
    return cam


# ---------------------------------------------------------------- imagem
def suave(u, tipo):
    if tipo == 'sai': return 1 - (1 - u) ** 3
    if tipo == 'macio': return u * u * (3 - 2 * u)
    return u


def ler_clipe(arq, de, n, vel):
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate,nb_frames', '-of', 'json', str(arq)], capture_output=True, text=True).stdout)['streams'][0]
    w, h = info['width'], info['height']; a, b = info['r_frame_rate'].split('/'); fr = float(a) / float(b)
    k0 = int(round(de * fr)); idx = [k0 + int(round(i * vel * fr / FPS)) for i in range(n)]; tot = idx[-1] - k0 + 1
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, k0 / fr - .001):.4f}', '-i', str(arq), '-frames:v', str(tot), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    q = len(raw) // (w * h * 3); fr_ = np.frombuffer(raw, 'uint8')[:q * w * h * 3].reshape(q, h, w, 3)
    if idx[-1] - k0 - q + 1 > 8: print(f'AVISO {arq.name}: faltaram {idx[-1] - k0 - q + 1} quadros no fim (repetiu o último)')
    return [fr_[min(q - 1, k - k0)] for k in idx]


def ler_lento(arq, de, n, vel):
    """plano desacelerado: o macOS cria os quadros do meio; um por vez para não brigar pela placa de vídeo"""
    import fcntl
    casa, prog = CASA, programa('lenta')
    with open(casa / 'lenta.fila', 'w') as tr:
        fcntl.flock(tr, fcntl.LOCK_EX)
        sai = casa / f'lenta-{os.getpid()}.mov'; r = subprocess.run([str(prog), str(arq), str(sai), str(int(round(de * FPS))), str(n), str(vel)], capture_output=True, text=True)
    if r.returncode: print('AVISO câmera lenta falhou, repetindo quadros:', r.stdout.strip()[:120]); return ler_clipe(arq, de, n, vel)
    q = ler_clipe(sai, 0, n, 1); sai.unlink(); return q


GRAO = None
def grao():
    global GRAO
    if GRAO is None:
        r = np.random.default_rng(7); GRAO = []
        for _ in range(6):
            a = r.normal(size=(H + 64, W + 64)).astype('float32'); b = np.asarray(Image.fromarray(a, 'F').filter(ImageFilter.GaussianBlur(.8)) if False else Image.fromarray(np.clip(a * 40 + 128, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.75)), 'float32') - 128; GRAO.append(b / b.std())
    return GRAO


_yy, _xx = np.mgrid[0:H, 0:W].astype('float32'); _r = np.sqrt(((_xx - W / 2) / (W * .72)) ** 2 + ((_yy - H * .46) / (H * .62)) ** 2); VINHETA = (1 - .34 * np.clip(_r - .42, 0, 1) ** 1.5)[..., None].astype('float32')
LUM = np.array([.2126, .7152, .0722], 'float32')
CORES = {   # contraste, saturação, exposição, sombra (rgb), luz (rgb), halo
    'cela':   (1.10, 1.06, 1.05, (-.006, .000, .008), (.014, .003, -.012), .34),
    'palacio': (1.08, 1.05, 1.05, (-.004, .000, .006), (.012, .004, -.010), .38),
    'neve':   (1.10, 1.04, 1.04, (-.004, .002, .010), (.006, .002, -.004), .26),
    'baile':  (1.10, 1.08, 1.05, (.002, -.002, .006), (.016, .004, -.014), .46),
    'memoria': (1.04, .96, 1.08, (.002, .002, .004), (.012, .006, -.006), .36),
    'hoje':   (1.05, 1.08, 1.06, (.0, .002, .004), (.008, .004, -.004), .22),
}


def revelar(im, cor, k, clarao=0.0, forca_grao=1.0, nit=1.0):
    con, sat, exp, som, luz, halo = CORES[cor]
    im = im.filter(ImageFilter.UnsharpMask(1.2, int(62 * nit), 1)); peq = im.resize((W // 6, H // 6), Image.BOX)
    clar = np.asarray(peq.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR), 'float32') / 255
    a = np.asarray(im, 'float32') / 255; a = a + (a - clar) * .09 * nit                      # presença (contraste local)
    a = np.clip(a * exp, 0, 1.2); l = a @ LUM
    a = l[..., None] + (a - l[..., None]) * sat
    a = np.where(a < .5, .5 * np.power(np.clip(a, 0, 1) * 2, con), 1 - .5 * np.power(np.clip(2 - 2 * a, 0, 2), con))   # curva de filme
    lc = np.clip(l, 0, 1)[..., None]; a = a + (1 - lc) ** 3 * np.array(som, 'float32') + lc ** 1.5 * np.array(luz, 'float32')
    pa = np.asarray(peq, 'float32') / 255; br = np.clip(pa - .62, 0, 1) / .38                 # halo quente das velas, como na película
    b8 = Image.fromarray((np.clip(br, 0, 1) * 255).astype('uint8')); g = np.asarray(b8.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR), 'float32') / 255
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(g * np.array([1.0, .62, .34], 'float32') * halo, 0, 1))
    a = a * VINHETA
    if clarao: a = a + (np.array([1.0, .93, .80], 'float32') - a) * clarao
    r = np.random.default_rng(k); G = grao(); t = G[int(r.integers(len(G)))]; y, x = r.integers(0, 64, 2); n = t[y:y + H, x:x + W]
    if r.integers(2): n = n[:, ::-1]
    lf = np.clip(a @ LUM, 0, 1); a = a + (n * (.008 + .027 * np.sqrt(lf) * (1 - lf)) * forca_grao)[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8'))


_VEIO = {}


def mesa(q, forca=1.0):
    """"mesa": 1 no plano: quando a cena termina em preto embaixo, completa a mesa polida com o reflexo de quem está sentado e o veio da madeira"""
    from scipy.ndimage import gaussian_filter1d as g1
    a = q.astype('float32') / 255; h0, w0 = a.shape[:2]
    if (h0, w0) not in _VEIO:
        r = np.random.default_rng(5); f = g1(g1(r.normal(size=(h0, w0)).astype('float32'), w0 / 16, axis=1), 1.8, axis=0); l = g1(g1(r.normal(size=(h0, w0)).astype('float32'), w0 / 7, axis=1), 9, axis=0)
        dy = (7 * np.sin(np.linspace(0, 5.1, w0)) + 4 * np.sin(np.linspace(1, 12.5, w0))).astype(int); idx = (np.arange(h0)[:, None] + dy[None]) % h0; f, l = np.take_along_axis(f, idx, 0), np.take_along_axis(l, idx, 0)        # o veio ondula de leve
        _VEIO[h0, w0] = 1 + .055 * f / f.std() + .11 * l / l.std()
    lin = g1((a[:, int(.35 * w0):int(.8 * w0)] @ LUM).mean(1), 3); y0, y1 = int(.6 * h0), int(.88 * h0); ye = y0 + int(np.argmin(np.diff(lin)[y0:y1]))        # borda da mesa
    h = h0 - ye; u = (np.arange(h) / h).astype('float32')[:, None, None]; ref = a[np.clip(ye - 8 - np.arange(h) * .95, 0, h0 - 1).astype(int)]
    ref = g1(g1(ref, 9, axis=0), 4, axis=1) * (1 - u) + g1(g1(ref, 34, axis=0), 14, axis=1) * u; ref = (ref * .45 + (ref @ LUM)[..., None] * .55) * np.array([1.0, .74, .52], 'float32')
    ram = np.clip((u * h / h0 - .012) / .075, 0, 1); ram = ram * ram * (3 - 2 * ram)
    a[ye:] = np.clip(a[ye:] + (ref * (.22 * (1 - u) + .10 * u) + np.array([.105, .062, .036], 'float32') * (.8 + .2 * u)) * _VEIO[h0, w0][:h][..., None] * ram * forca, 0, 1)
    return (a * 255 + .5).astype('uint8')


class Plano:
    def __init__(s, P, M, p, so=None):
        s.p, s.M = p, M; s.n = p['q1'] - p['q0']; s.P = P; s.quadros = s.foto = None
        if 'clipe' in p:
            arq = P / 'clipes/x2' / f"{p['clipe']}.mov"; s.arq = arq if arq.exists() else P / 'clipes' / f"{p['clipe']}.mp4"
            if so is None: s.quadros = (ler_lento if p.get('vel', 1) < .985 and s.arq.suffix == '.mov' else ler_clipe)(s.arq, p.get('de', 0), s.n, p.get('vel', 1))
            else: s.quadros = {so: ler_clipe(s.arq, p.get('de', 0) + so * p.get('vel', 1) / FPS, 1, 1)[0]}
            if p.get('mesa'): s.quadros = {k: mesa(q, p['mesa']) for k, q in (s.quadros.items() if isinstance(s.quadros, dict) else enumerate(s.quadros))}
        else:
            import viva
            if p.get('vida', 1): s.foto = viva.Foto(P, p); return
            im = Image.open(viva.achar(P, p['quadro'])).convert('RGB'); zm = max(p.get('zoom', [1.0, 1.06])); f = max(W / im.width, H / im.height) * zm * 1.04
            s.img = im.resize((int(im.width * min(1, f)), int(im.height * min(1, f))), Image.LANCZOS) if f < 1 else im

    def base(s, i):
        if s.foto: return s.foto.quadro(suave(i / max(1, s.n - 1), s.p.get('curva', 'reta')), (s.p['q0'] + i) / FPS)
        im = Image.fromarray(s.quadros[i]) if s.quadros is not None else s.img
        u = suave(i / max(1, s.n - 1), s.p.get('curva', 'reta')); z0, z1 = s.p.get('zoom', [1.0, 1.04]); c0, c1 = s.p.get('foco', [[.5, .45], [.5, .45]]) if isinstance(s.p.get('foco', [[0]])[0], list) else (s.p['foco'], s.p['foco'])
        z = z0 + (z1 - z0) * u; e = max(W / im.width, H / im.height) * z; vw, vh = W / e, H / e
        cx = np.clip((c0[0] + (c1[0] - c0[0]) * u) * im.width, vw / 2, im.width - vw / 2); cy = np.clip((c0[1] + (c1[1] - c0[1]) * u) * im.height, vh / 2, im.height - vh / 2)
        if s.p.get('espelho'): im = im.transpose(Image.FLIP_LEFT_RIGHT); cx = im.width - cx
        return im.transform((W, H), Image.AFFINE, (1 / e, 0, cx - vw / 2, 0, 1 / e, cy - vh / 2), Image.BICUBIC)

    def quadro(s, i, leg, cams):
        p = s.p; k = p['q0'] + i; t = k / FPS; im = s.base(i)
        for ex in p.get('camadas', []): im = EXTRAS[ex['tipo']](im, i, t, ex)
        cl = 0.0
        if p.get('clarao'): cl = max(0, p['clarao'] * (1 - i / 5)) if i < 5 else 0
        im = revelar(im, p.get('cor', 'cela'), k, cl, p.get('grao', 1.0), p.get('nitidez', 1.0)).convert('RGBA')
        for c in cams: c(im, t)
        leg.desenha(im, t); return im.convert('RGB')


def neve(im, i, t, ex):
    """flocos em três profundidades, para quadro parado ganhar vida"""
    r = np.random.default_rng(ex.get('semente', 3)); cam = Image.new('L', (W, H), 0); d = ImageDraw.Draw(cam)
    for n, tam, v, op in ((170, 2.2, 150, 120), (70, 4.2, 300, 150), (18, 9, 620, 95)):
        x0, y0, vx, f = r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(-60, 20, n), r.uniform(0, 6, n)
        for a, b, c, g in zip(x0, y0, vx, f):
            x = (a + c * t + 14 * np.sin(t * 1.3 + g)) % W; y = (b + v * t) % H; d.ellipse([x - tam, y - tam * 1.25, x + tam, y + tam * 1.25], fill=op)
    cam = cam.filter(ImageFilter.GaussianBlur(1.6)); im.paste((236, 240, 246), (0, 0), cam); return im


EXTRAS = {'neve': neve}


# ---------------------------------------------------------------- cartelas do episódio
def contador(T, c):
    """número que dispara: "conta": {"v": [1, 18791680], "de": "f19:quase", "ate": "f19:milhões", "px": 150}, com "de" e "ate" do letreiro inteiro"""
    q = c['conta']; a, b, t0, t1 = (momento(T, x) for x in (q['de'], q['ate'], c['de'], c['ate'])); px = q['px']; cor = {'ouro': OURO, 'branco': BRANCO}[q.get('cor', 'ouro')]; selo = {d: carimbo(d, px, cor, 1.0) for d in '0123456789.'}; L = max(selo[d][2] for d in '0123456789'); v0, v1 = q['v']
    def des(im, t):
        if not t0 <= t < t1: return
        k = min(1, max(0, (t - a) / max(.01, b - a))); k = k * k * (3 - 2 * k); n = v1 if k >= 1 else int(v0 * (v1 / v0) ** k); s = f'{n:,}'.replace(',', '.'); larg = [L if d != '.' else selo['.'][2] for d in s]; x = c['x'] - sum(larg) / 2; bate = 1 + .10 * max(0, 1 - (t - b) / .16) if t >= b else 1
        cam = Image.new('RGBA', (int(sum(larg) + px), int(px * 2.1)), (0, 0, 0, 0)); xx = px * .5
        for d, lw in zip(s, larg): g, m, w, _ = selo[d]; cam.alpha_composite(g, (int(xx + (lw - w) / 2 - m), 0)); xx += lw
        if bate > 1: cam = cam.resize((int(cam.width * bate), int(cam.height * bate)), Image.BICUBIC)
        im.alpha_composite(cam, (max(0, int(c['x'] - cam.width / 2)), max(0, int(c['y'] - px * .45 - (cam.height - px * 2.1) / 2))))
    return des


def fazer_cartelas(T, M):
    out = []
    for c in M.get('cartelas', []):
        if c.get('conta'): out.append(contador(T, c)); continue
        cam = cartela([[tuple([w[0], w[1], {'ouro': OURO, 'branco': BRANCO}[w[2]]] + ([w[3]] if len(w) > 3 else [])) for w in l] for l in c['linhas']], c['x'], c['y'], c.get('alinha', 'esq'), c.get('leading', .9))
        t0 = 0 if c['de'] == 0 else momento(T, c['de']) - .03; t1 = momento(T, c['ate']) if c.get('ate') is not None else 1e9; ent, sai = c.get('entra', .12), c.get('sai', 0)
        t1 = next(((p['q0'] - .5) / FPS for p in M['planos'] if abs(p['q0'] / FPS - t1) < 4 / FPS), t1)     # sai junto com o corte: nem um quadro em cima do plano seguinte
        if c.get('escurece'):      # sombra macia atrás do título, para ler em qualquer tela (4º número: até que x escurece)
            y0, y1, op, *ate = c['escurece']; g = np.exp(-(((np.arange(H) - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 4)) * op; lado = np.clip(((ate[0] if ate else 1e9) - np.arange(W)) / 260 + .5, 0, 1); al = Image.fromarray(np.outer(g * 255, lado * lado * (3 - 2 * lado)).astype('uint8')); f = Image.merge('RGBA', [Image.new('L', (W, H), v) for v in (14, 11, 11)] + [al]); f.alpha_composite(cam); cam = f
        def des(im, t, cam=cam, t0=t0, t1=t1, ent=ent, sai=sai, c=c):
            if not t0 <= t < t1: return
            a = 1.0 if t0 == 0 or ent == 0 else min(1, (t - t0) / ent)
            if sai: a = min(a, max(0, (t1 - t) / sai))
            if a >= .999: im.alpha_composite(cam); return
            x = cam.copy(); x.putalpha(cam.getchannel('A').point(lambda v: int(v * a))); im.alpha_composite(x)
        out.append(des)
    return out


# ---------------------------------------------------------------- execução
def chave(P, R, T, M, p):
    """plano que não mudou não é refeito: a chave junta o plano, as palavras e cartelas do trecho e o código"""
    a, b = p['q0'] / FPS - 1, p['q1'] / FPS + 1; pal = [x for f in T['falas'] for x in f['palavras'] if a < x['t'] < b]
    car = [c for c in M.get('cartelas', []) if (0 if c['de'] == 0 else momento(T, c['de'])) < b and (momento(T, c['ate']) if c.get('ate') is not None else 1e9) > a]
    import viva
    fon = P / 'clipes/x2' / f"{p['clipe']}.mov" if 'clipe' in p else viva.achar(P, p['quadro']); mt = fon.stat().st_mtime if fon.exists() else 0; ex = [x for b in p.get('bonecos', []) if 'peca' in b for x in [P / f"quadros/pecas/{b['peca']}.png"]] + ([P / 'voz/voz.wav'] if '"fala"' in json.dumps([p.get('mexe'), p.get('bonecos')]) else []); mt = [mt] + [x.stat().st_mtime for x in ex if x.exists()] if ex else mt
    viz = [q.get('legenda_y') for q in M['planos'] if q['q1'] > p['q0'] - FPS and q['q0'] < p['q1']]; return hashlib.sha1(json.dumps([p, viz, pal, car, M.get('sem_legenda'), mt, [f.get('destaque') for f in R['falas']], pathlib.Path(__file__).read_text(), '' if 'clipe' in p else AQUI.joinpath('viva.py').read_text()], sort_keys=True).encode()).hexdigest()[:12]


def um_plano(a):
    P, idx, tmp = a; R, T, M = tabela(P); p = M['planos'][idx]; pl = Plano(P, M, p); leg = Legenda(grupos(R, T, M)); cams = fazer_cartelas(T, M); final = tmp / f"{p['id']}-{chave(P, R, T, M, p)}.mov"; arq = tmp / f"_{p['id']}.mov"
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'prores_ks', '-profile:v', '2', '-qscale:v', '7', '-pix_fmt', 'yuv422p10le', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', str(arq)], stdin=subprocess.PIPE)
    for i in range(pl.n): ff.stdin.write(pl.quadro(i, leg, cams).tobytes())
    ff.stdin.close(); ff.wait(); [v.unlink() for v in tmp.glob(f"{p['id']}-*.mov")]; arq.rename(final); return p['id'], pl.n


def main():
    P = pathlib.Path(sys.argv[1]).resolve(); R, T, M = tabela(P); (P / 'saida').mkdir(exist_ok=True)
    if '--quadro' in sys.argv:
        leg = Legenda(grupos(R, T, M)); cams = fazer_cartelas(T, M)
        for ts in sys.argv[sys.argv.index('--quadro') + 1:]:
            k = min(M['planos'][-1]['q1'] - 1, int(round(float(ts) * FPS))); p = next(p for p in M['planos'] if p['q0'] <= k < p['q1'])
            Plano(P, M, p, k - p['q0']).quadro(k - p['q0'], leg, cams).save(P / f'saida/q_{float(ts):05.2f}.jpg', quality=93)
        return
    tmp = P / 'saida/_planos'; tmp.mkdir(exist_ok=True); so = sys.argv[sys.argv.index('--planos') + 1].split(',') if '--planos' in sys.argv else None
    nome = lambda p: tmp / f"{p['id']}-{chave(P, R, T, M, p)}.mov"
    faz = [i for i, p in enumerate(M['planos']) if (not so or p['id'] in so) and not nome(p).exists()]; faz.sort(key=lambda i: M['planos'][i]['q0'] - M['planos'][i]['q1'])
    with cf.ProcessPoolExecutor(int(os.environ.get('JUNTOS', 6))) as ex: list(ex.map(um_plano, [(P, i, tmp) for i in faz]))
    lst = tmp / 'lista.txt'; lst.write_text(''.join(f"file '{nome(p)}'\n" for p in M['planos']))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(P / 'saida/imagem.mov')], check=True)
    print(f"{len(faz)} planos refeitos de {len(M['planos'])}, {T['duracao']:.1f} s, média {T['duracao'] / len(M['planos']):.2f} s por plano")


if __name__ == '__main__': main()
