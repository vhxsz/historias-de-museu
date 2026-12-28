"""Teatro de recortes: ajuda o montagem.py de cada episódio a mover atores em camadas. Tudo que se mexe pode ser um número ou uma função de u (0 a 1 dentro do plano).
Ator('pasta', palco=(largura, altura), ancora=(x, y)).em(X, Y, E, G) põe o ator na tela: X e Y em fração da tela, E em pontos de tela por ponto do palco, G em graus.
.camada('capuz', pivo=(x, y), dx=, dy=, g=, k=) devolve o boneco daquela camada, colado no corpo e com o gesto próprio dela.   olho/boca: gesto(nome, x, y, r, ...) converte ponto do palco para a fração da peça."""
import json, math, pathlib
W, H = 1080, 1920
f = lambda v: v if callable(v) else (lambda u: v)
def suave(a, b, x=0., y=1.): return lambda u: x + (y - x) * (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (u - a) / max(b - a, 1e-6))))
def chega(a, b, x=0., y=1.): return lambda u: x + (y - x) * (1 - (1 - min(1, max(0, (u - a) / max(b - a, 1e-6)))) ** 3)
def reta(x, y, a=0., b=1.): return lambda u: x + (y - x) * min(1, max(0, (u - a) / max(b - a, 1e-6)))
def mola(a, b, x=0., y=1., forca=2.2):
    """chega passando um pouco do ponto e volta"""
    def g(u): k = min(1, max(0, (u - a) / max(b - a, 1e-6))); return x + (y - x) * (1 + (forca + .0) * (k - 1) ** 3 + (forca - 1) * (k - 1) ** 2)
    return g
def onda(alto, vezes, fase=0.): return lambda u: alto * math.sin(6.2832 * (vezes * u + fase))
def soma(*v): return lambda u: sum(f(x)(u) for x in v)
def vezes(a, b): return lambda u: f(a)(u) * f(b)(u)
def passos(*p):
    """valor que muda em degraus rápidos: passos((0, 1), (.4, 2)) vale 1 até .4 e depois 2"""
    def g(u):
        v = p[0][1]
        for i, (t, x) in enumerate(p[1:], 1): v = v + (x - v) * (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (u - t) / .07)))
        return v
    return g
def chaves(v, n=25, casas=4):
    if not callable(v): return v
    t = [i / (n - 1) for i in range(n)]; o = [round(v(u), casas) for u in t]
    return o[0] if max(o) - min(o) < 10 ** -casas * 1.5 else dict(t=[round(x, 4) for x in t], v=o, curva='reta')


class Ator:
    def __init__(s, pasta, palco, ancora, n=25): s.d = json.loads((pathlib.Path(pasta) / 'pecas.json').read_text()); s.palco, s.a, s.n = palco, ancora, n; s.em()
    def em(s, X=.5, Y=.5, E=.5, G=0., **k): s.X, s.Y, s.E, s.G, s.k = f(X), f(Y), f(E), f(G), k; return s
    def caixa(s, nome): return s.d[nome]['caixa']
    def ponto(s, x, y, u=0.):
        """ponto do palco do ator -> fração da tela"""
        c, q = math.cos(math.radians(s.G(u))), math.sin(math.radians(s.G(u))); a, b = (x - s.a[0]) * s.E(u), (y - s.a[1]) * s.E(u); return s.X(u) + (a * c - b * q) / W, s.Y(u) + (a * q + b * c) / H
    def camada(s, nome, pivo=None, dx=0, dy=0, g=0, k=1, de_fora=None, **o):
        """de_fora=(x, y, escala): peça solta, posta no palco do ator com o centro dela nesse ponto"""
        x0, y0, x1, y1 = s.d[nome]['caixa']; dx, dy, g, k = f(dx), f(dy), f(g), f(k); alt = y1 - y0
        if de_fora: cx, cy, e = de_fora; pv = o.pop('pv', [.5, .5]); px, py = cx, cy; alt = s.d[nome]['tam'][1] * e
        else: px, py = pivo or s.a; pv = [round((px - x0) / (x1 - x0), 4), round((py - y0) / (y1 - y0), 4)]
        def lugar(u): c, q = math.cos(math.radians(s.G(u))), math.sin(math.radians(s.G(u))); a, b = (px - s.a[0] + dx(u)) * s.E(u), (py - s.a[1] + dy(u)) * s.E(u); return s.X(u) + (a * c - b * q) / W, s.Y(u) + (a * q + b * c) / H
        C = lambda v, casas=4: chaves(v, s.n, casas); return dict(dict(peca=nome, pivo=pv, x=C(lambda u: lugar(u)[0], 5), y=C(lambda u: lugar(u)[1], 5), gira=C(lambda u: s.G(u) + g(u), 3), tam=C(lambda u: alt * s.E(u) * k(u) / H, 5), sombra=0), **{**s.k, **o})
    def gesto(s, nome, x, y, r, dx=0, dy=0, **o):
        """gesto dentro da peça, em pontos do palco (dx e dy também)"""
        x0, y0, x1, y1 = s.d[nome]['caixa']; w = x1 - x0; m = dict(x=round((x - x0) / w, 4), y=round((y - y0) / (y1 - y0), 4), r=round(r / w, 4), **o)
        if dx: m['dx'] = round(dx / w, 5)
        if dy: m['dy'] = round(dy / w, 5)
        return m


# movimento leve: figura recortada anda, gira e entra inteira; a pintura em si não incha, não torce e não ondula
def exageros(planos, inicio=3.):
    """gestos que entortam a pintura além do limite. Nos primeiros segundos só vale piscar e olhar"""
    ruim, t = [], 0.
    for p in planos:
        t0 = p['q0'] / 24 if 'q0' in p else t; t = t0 + p.get('dur', 1.1)
        for nome, lista in [('pintura', p.get('mexe', []))] + [(b.get('peca', '?'), b.get('mexe', [])) for b in p.get('bonecos', []) if isinstance(b, dict)]:
            for m in lista:
                r = m.get('r', .1); olho = r <= .06 and not m.get('gira') and not m.get('incha'); d = math.hypot(m.get('dx', 0), m.get('dy', 0))
                if abs(m.get('incha', 0)) > .02 or abs(m.get('gira', 0)) > 2.5 or d > (.0155 if olho else .006) or m.get('abre', 0) > .010 or m.get('forca', 0) > .006 * ('mar' in m) + 1 * ('mar' not in m) or (t0 < inicio and not olho): ruim.append((p['id'], nome, {k: v for k, v in m.items() if k in ('gira', 'incha', 'dx', 'dy', 'abre', 'forca', 'r')}))
        z = p.get('zoom', [1, 1])
        if isinstance(z, (list, tuple)) and max(z) / min(z) > 1.30: ruim.append((p['id'], 'zoom forte', list(z)))
    return ruim
