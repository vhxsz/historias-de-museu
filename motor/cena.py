"""O que toda montagem usa: planos, letreiros na faixa, gente que pisca e olha, carimbos, lágrimas, moedas e sons.
No montagem.py do episódio:
    import os, pathlib, sys; P = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, os.environ['MOTOR'])
    from cena import *; abre(P)                                                    # abre(P, cor='hoje') troca a cor padrão
    noivo = ator('no', (2356, 3233), (919, 1234), ((755, 1232), (1076, 1238)), 30)  # vira função: noivo(X, Y, E, G, pisca=[(a, b)], olhar=[(dx, dy, a, b)])
    T1 = faixa([('A PRAGA', 150, 'branco'), ('DA DANÇA', 160, 'ouro')], de=0, ate='f01:e-0.04')   # só na capa e nos primeiros quadros
    p('p01', 0, **FUNDO('istambul', 1.0, x=.4), bonecos=noivo(.5, .4, .6) + [pano(T1)])
    fecha(['-f01:e'])                                                              # a legenda entra quando a faixa sai; grava montagem.json e avisa de movimento forte
    no = momentos(); trilha('rei-da-montanha.mp3', [143.3, 'f08:aprovado'], [toc(no('p02', .1))])   # grava som.json
X e Y são o lugar dos olhos (ou do meio) na tela, em fração; E é a escala (pontos de tela por ponto do palco); u vai de 0 a 1 dentro do plano."""
import json, math, pathlib
from palco import *
from montar import cartela, fonte
L, C, D, BASE = [], [], {}, {}; sen, cos, pi = math.sin, math.cos, math.pi; _P = [None]


def abre(pasta, **padrao): _P[0] = pathlib.Path(pasta); L.clear(); C.clear(); D.clear(); D.update(json.loads((_P[0] / 'pecas.json').read_text())); BASE.clear(); BASE.update(dict(dict(cor='palacio', fundo=0, lado=0, chama=.15, curva='reta'), **padrao))
def p(id, em, quadro, zoom=(1, 1), foco=(.5, .5), **k): L.append(dict(id=id, em=em, quadro=quadro, zoom=list(zoom), foco=list(foco) if not isinstance(foco[0], (list, tuple)) else [list(x) for x in foco], **{**BASE, **k}))
def FUNDO(quadro, z=1.0, z2=None, x=.5, y=.5, **k): return dict(quadro=quadro, zoom=(z, z2 or z), foco=(x, y), **k)
BAIXA = dict(legenda_y=1430)                     # legenda mais baixa quando há rosto no meio da tela (1430 é o limite)


# ------------------------------------------------ peças soltas e movimentos
def solta(nome, x, y, alt, g=0, pivo=(.5, .5), n=25, **k):
    if 'alfa' in k: k['alfa'] = chaves(f(k['alfa']), n)
    return dict(dict(peca=nome, pivo=list(pivo), x=chaves(f(x), n), y=chaves(f(y), n), tam=chaves(f(alt), n), gira=chaves(f(g), n, 3), sombra=.4), **k)
def larga(nome, x, y, larg, g=0, **k): t = D[nome]['tam']; return solta(nome, x, y, (lambda u: f(larg)(u) * W * t[1] / t[0] / H) if callable(larg) else larg * W * t[1] / t[0] / H, g, **k)          # igual a solta, com a largura em fração da tela
def luzes(q): return [dict(peca='brilho', pivo=[.5, .5], x=x, y=y, tam=dict(t=[a, a + .16, a + .42], v=[0, t, 0]), gira=[0, 45], sombra=0, some=1, de=a) for x, y, a, t in q]
bate = lambda alto, vezes, fase=0: (lambda u: alto * abs(sen(pi * (vezes * u + fase))))          # sobe e desce, sempre do mesmo lado
def cai(a, d, de=-1.2, q=.012): return lambda u: de * (1 - min(1, max(0, (u - a) / d)) ** 2) - q * sen(pi * min(1, max(0, (u - a - d) / .10)))          # queda com um quique no fim
SOBE = lambda a, y, de=.75: (lambda u: y + de * (1 - mola(a, a + .20, 0, 1, 1.9)(u)))          # entra por baixo
raios = lambda x=.5, y=.45, alt=.9, luz=1., **k: dict(dict(peca='raios', pivo=[.5, .5], x=x, y=y, tam=alt, gira=[0, 14], sombra=0, luz=luz), **k)
def turma(nome, x, topo, pula=0., vez=3., fase=0., luz=1.): return solta(nome, x, soma(1.03, bate(-pula, vez, fase)), 1.03 - topo, pivo=(.5, 1), luz=luz)          # fileira que vai até o pé da tela; topo = altura das cabeças
def brota(nome, x, y, alt, g, a, d=.14, **k): return solta(nome, x, y, lambda u: max(.0005, alt * mola(a, a + d, .1, 1)(u)), g, some=1, de=a, **k)          # aparece crescendo
def carimba(nome, x, y, alt, g, a, luz=1., **k): return solta(nome, x, y, lambda u: alt * (1 + 1.1 * (1 - min(1, max(0, (u - a) / .10))) ** 2), g, some=1, de=a, sombra=0, luz=luz, **k)          # carimbo que bate
def lagrimas(q, nome='lagrima'): return [solta(nome, x, lambda u, a=a, d=d, y0=y0, y1=y1: y0 + (y1 - y0) * min(1, max(0, (u - a) / d)) ** 2, t, 0, some=1, de=a, fim=min(.999, a + d), sombra=.15) for x, y0, y1, t, a, d in q]
def flores(q, **k): return [solta(f'flor{n}', x, y, a, g, sombra=.4, **k) for n, x, y, a, g in q]
def fumaca(x, y, a, alt=.15, puf='fum0'): return [solta(puf, x, y, lambda u: alt * chega(a, min(1, a + .42))(u) + .001, 0, some=1, de=a, sombra=.1, alfa=suave(a + .22, 1, .9, .1))]
def vela(x, y, alt, a=0, n=11):
    """castiçal com a chama trocando de desenho"""
    yc = y - alt * .985; return [solta('vela', x, y, alt, 0, pivo=(.5, 1), sombra=.35)] + [solta(f'chama{(i + a) % 3}', x, yc, alt * .26, 0, pivo=(.5, .92), sombra=0, some=1, de=i / n, fim=(i + 1) / n - .002) for i in range(n)]
def troca(nomes, n, faz, de=0., ate=1.):
    """desenhos que se revezam, como chama ou fio de sal: faz(nome, a, b) devolve a peça"""
    d = (ate - de) / n; return [faz(nomes[i % len(nomes)], de + i * d, min(.999, de + (i + 1) * d - .002)) for i in range(n)]


# ------------------------------------------------ letreiro dentro da faixa: o tamanho da letra e a altura saem sozinhos
def cabe(t, larg, px):
    while fonte(px).getlength(t) > larg: px -= 2
    return px
def _alto(ls, leading): return cartela([[(a, b, (255, 255, 255)) for a, b, _ in l] for l in ls], 500, 400, 'meio', leading).getchannel('A').point(lambda v: 255 if v > 200 else 0).getbbox()
def faixa(linhas, y=.069, de=None, ate=None, extra=0):
    """só para a capa e os primeiros quadros (até 3,2 s); depois disso fecha() para tudo. linhas = [(texto, tamanho máximo, cor)]; y = topo da faixa; devolve a peça e guarda o letreiro"""
    n = 'faixa1' if len(linhas) == 1 else 'faixa'; e = 960 / D[n]['tam'][0]; alt = D[n]['tam'][1] * e; meio = y * H + (4 + (103 if n == 'faixa1' else 165)) * e + extra; ls = [[[t, cabe(t, 735, px), cor]] for t, px, cor in linhas]
    if de is not None: b = _alto(ls, 1.02); C.append(dict(de=de, ate=ate, x=500, y=round(400 + meio - (b[1] + b[3]) / 2), alinha='meio', leading=1.02, linhas=ls))
    return n, y, alt / H
def linha(texto, px, cor, topo, de, ate=None): b = _alto([[(texto, px, cor)]], 1); C.append(dict(de=de, ate=ate, x=500, y=round(400 + topo - b[1]), alinha='meio', leading=1, linhas=[[[texto, px, cor]]]))          # linha solta, com o alto da letra em "topo" (pontos de tela)
def etiqueta(texto, x, y, larg, de, ate, entra=.10, cor='ouro'):
    """faixa pequena: larg em fração da largura da tela"""
    e = larg * W / D['faixa1']['tam'][0]; alt = D['faixa1']['tam'][1] * e; px = cabe(texto, 800 * e, 90); b = _alto([[(texto, px, cor)]], 1); topo = y * H; C.append(dict(de=de, ate=ate, x=round(x * W), y=round(400 + topo + 119 * e - (b[1] + b[3]) / 2), alinha='meio', leading=1, linhas=[[[texto, px, cor]]])); c = y + alt / H * .42
    return solta('faixa1', x, c, lambda u: alt / H * mola(entra, entra + .12, .2, 1)(u), 0, pivo=(.5, .42), sombra=.35, some=1, de=entra)
def pano(q, entra=None, **k):
    """a faixa em si, dentro do plano; entra = instante em que ela abre"""
    n, y, alt = q; c = y + alt * .42; return solta(n, .463, c, alt if entra is None else (lambda u: alt * mola(entra, entra + .12, .2, 1)(u)), 0, pivo=(.5, .42), sombra=.35, **({} if entra is None else dict(some=1, de=entra)), **k)


# ------------------------------------------------ atores
def olhos(at, nome, pts, r, mov): return [at.gesto(nome, x, y, r, dx=dx, dy=dy, de=a, ate=b) for dx, dy, a, b in mov for x, y in pts]
def pessoa(at, nome, X, Y, E, G=0, pisca=(), olhar=(), luz=1., pts=(), r=30, np_=2, sombra=.35, pisco=(), sobre=(), **k):
    """pisca = [(de, até)] fecha os dois olhos; pisco = piscadela com um olho só; olhar = [(dx, dy, de, até)]; sobre = [(peça, opções)] camadas por cima do corpo, por exemplo o rosto verde com alfa"""
    at.em(X, Y, E, G, **k); return [at.camada(nome, luz=luz, sombra=sombra, mexe=olhos(at, nome, pts, r, olhar))] + [at.camada(n, **{**o, **({'alfa': chaves(f(o['alfa']))} if 'alfa' in o else {})}) for n, o in sobre] + [at.camada(f'{nome}_p{q}', some=1, de=i, fim=j, luz=luz) for i, j in pisca for q in range(np_)] + [at.camada(f'{nome}_p0', some=1, de=i, fim=j, luz=luz) for i, j in pisco]
def ator(nome, palco, ancora, pts=(), r=30, np_=2):
    at = Ator(_P[0], palco, ancora); g = lambda X, Y, E, G=0, **k: pessoa(at, k.pop('corpo', nome), X, Y, E, G, pts=pts, r=r, np_=np_, **k); g.at = at; return g
def xicara(cheia, frente, palco, boca):
    """xícara no pires: X e Y no meio da boca; dentro = o que cai ou sai dela; vap = força do vapor (0 apaga); corpo e borda trocam o desenho (por exemplo sem pires)"""
    at = Ator(_P[0], palco, boca)
    def g(X, Y, E, G=0, dentro=None, vap=1., corpo=None, sombra=.35, borda=None, **k): at.em(X, Y, E, G, **k); a = [at.camada(corpo or cheia, sombra=sombra)]; b = [at.camada(borda or frente, sombra=0)] if dentro is not None else []; x, y = f(X), f(Y); return a + list(dentro or []) + b + ([dict(vapor=[x(.5), y(.5) - .015, vap * f(E)(.5) * 1.6, 1.])] if vap else [])
    g.at = at; return g


# ------------------------------------------------ fim: grava os dois arquivos
def fecha(sem_legenda, **k):
    (_P[0] / 'montagem.json').write_text(json.dumps(dict(sem_legenda=sem_legenda, cartelas=C, planos=L, **k), ensure_ascii=False, indent=1)); print(len(L), 'planos', len(C), 'letreiros'); q = exageros(L)
    if q: print('MOVIMENTO FORTE:', q)
    from montar import tabela, faixa_tarde
    _, T, M = tabela(_P[0]); q = faixa_tarde(T, M)
    if q: raise SystemExit(f'PAREI: faixa no alto depois da abertura em {q}. Ela só vale na capa e nos primeiros quadros.')
def momentos():
    """no('p02', .3) = segundo do vídeo em que o plano p02 está em 30%, para qualquer voz"""
    from montar import tabela, FPS
    q = {x['id']: (x['q0'] / FPS, x['q1'] / FPS) for x in tabela(_P[0])[2]['planos']}; g = lambda id, u: round(q[id][0] + u * (q[id][1] - q[id][0]), 3); g.q = q; return g
def fx(arq, ini, em, db, dur, sai=.12, ent=.004, **k): return dict(arq=arq, ini=ini, em=em, db=db, dur=dur, sai=sai, ent=ent, **k)
pop = lambda em, db=-6: fx('pop.wav', 0, em, db, .16, .05); toc = lambda em, db=-5, dur=.36: fx('batida-madeira.ogg', .74, em, db, dur); papel = lambda em, db=-10: toc(em, db, .16)
gole = lambda em, db=-6: fx('gole.ogg', 3.12, em, db, .40, .2, .02); sino = lambda em, db=-9: fx('sino.wav', 0, em, db, .9, .4); vento = lambda em, db=-13: fx('vento.wav', 0, em, db, .45, .1, .02)
def trilha(arquivo, casa, efeitos, db=-18, **k): (_P[0] / 'som.json').write_text(json.dumps({'musica': dict(arquivo=arquivo, casa=casa, db=db, abaixa=-4, entra=.05, sai=.6, nivela=1, **k), 'nativo': {'mudo': 1}, 'efeitos': efeitos}, ensure_ascii=False, indent=1))


# ------------------------------------------------ atalhos para gente feita com base.py
def quem(nome, ancora, olhos=(), r=26, passo=20):
    """como ator(), mas o palco sai das medidas da peça e o olhar comprido se divide sozinho em passos leves. ancora = meio dos olhos; olhos = [(x, y), ...]"""
    at = Ator(_P[0], tuple(D[nome]['palco']), ancora); n_ = sum(f'{nome}_p{i}' in D for i in range(6))
    def g(X, Y, E, G=0, olhar=(), **k):
        o = []
        for dx, dy, a, b in olhar: n = max(1, math.ceil(math.hypot(dx, dy) / passo)); o += [(dx / n, dy / n, a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
        return pessoa(at, nome, X, Y, E, G, olhar=o, pts=olhos, r=r, np_=n_, **k)
    g.at = at; return g
def vai(ts, vs):
    """caminho por pontos: vai([0, .3, 1], [a, b, c])"""
    import numpy as np; return lambda u: float(np.interp(u, ts, vs))
def mesa(yt=.70, larg_=1.10, nome='mesa'):
    """tampo na altura yt; alarga sozinha até o pé da tela"""
    larg_ = max(larg_, (1.02 - yt) * H * D[nome]['tam'][0] / D[nome]['tam'][1] / W); return [larga(nome, .5, yt + larg_ * W * D[nome]['tam'][1] / D[nome]['tam'][0] / H / 2, larg_, sombra=.35)]
def chuva(q, v0=-.15, v1=1.2):
    """q = [(peça, x, tamanho, giro, começo, duração)] cai o plano inteiro"""
    return [solta(n, x, lambda u, a=a, d=d: v0 + (v1 - v0) * max(0, (u - a) / d), t, reta(g, g + 80), sombra=.25) for n, x, t, g, a, d in q]
def festa(): return [solta(f'papel{i}', x, reta(a, b), .62, reta(0, g), sombra=0) for i, x, a, b, g in ((0, .28, -.05, .50, 10), (1, .72, -.20, .42, -12), (2, .50, .25, .85, 14))]
