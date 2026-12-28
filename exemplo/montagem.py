"""gera montagem.json e som.json da praga da dança. Rodar depois de pintura e pecas"""
import os, pathlib, sys; P = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, os.environ['MOTOR'])
from cena import *; abre(P)
F = lambda n: (lambda z=1.0, z2=None, x=.5, y=.5, **k: FUNDO(n, z, z2, x, y, **k)); AZ, OC, VE, CL = map(F, ('azul', 'ocre', 'verde', 'claro')); RUA, TOR, PRA, TAV, B1, B2, B3 = map(F, ('rua', 'torre', 'praca', 'taverna', 'baile', 'baile2', 'gente1'))
mu = quem('mulher', (688, 475), [(595, 475), (766, 475)], 24); ma = quem('marido', (1182, 640), [(1022, 645), (1334, 634)], 32); me = quem('medico', (884, 988), [(777, 989), (986, 988)], 22)
do = quem('doutor', (927, 628), [(862, 631), (995, 625)], 20); pr = quem('prefeito', (1011, 516), [(920, 518), (1098, 514)], 20); al = quem('alaude', (1067, 588), [(939, 559), (1164, 612)], 26); ga = quem('gaita', (1000, 650))
def dan(n, x, y, alt, fase=0., v=2, **k): return [solta(n, x, soma(y, bate(-.018, v, fase)), alt, onda(4.5, v / 2, fase / 2), n=41, sombra=.45, **k)]          # figura que dança: pula e balança inteira, sem torcer a pintura
def pe(x, y, larg, v=3, fase=0.): return [larga('sapato', x, soma(y, bate(-.022, v, fase)), larg, onda(5, v / 2, fase / 2), n=41, sombra=.45)]
def suor(X, Y): return lagrimas([(X - .17, Y, Y + .16, .035, .10, .5), (X + .19, Y - .03, Y + .14, .040, .32, .5), (X - .10, Y + .02, Y + .2, .032, .55, .42)])
def placa(n, larg, y, a=0, g=-3, x=.463): return [larga(n, x, soma(y, cai(a, .16)), larg, g, some=1, de=max(0, a), sombra=.5)]
def palco(y=.60): return [larga('tablado', .5, y + 1.08 * W * D['tablado']['tam'][1] / 1700 / H / 2, 1.08, sombra=.4)]
def carro(x, y, larg=.92): h = larg * W / H; return [larga('carroca', x, y, larg, sombra=.45)] + [larga('roda', soma(x, dx * larg), y + .17 * h, larg * .36, onda(40, .25), sombra=.4) for dx in (-.29, .29)]

# f01  Essa mulher começou a dançar na rua… e não conseguia mais parar!
T1 = faixa([('NÃO PARAVA', 150, 'branco'), ('DE DANÇAR', 160, 'ouro')], de=0, ate='f01:e-0.04')          # a faixa só existe na capa e nos primeiros quadros
p('p01', 0, **RUA(1.0), bonecos=mu(.46, .405, .92, olhar=[(16, 4, .30, .44)], pisca=[(.72, .86)]) + dan('gorro', .20, .85, .25, 0, 2) + dan('rosa', .72, .85, .25, .5, 2) + [pano(T1)])
p('p02', 'f01:dançar-0.04', **OC(1.0), bonecos=dan('par', .46, .52, .52) + [pano(T1)], **BAIXA)
p('p03', 'f01:e-0.04', **AZ(1.0), bonecos=mu(.46, .42, 1.12, olhar=[(-14, 0, .12, .24), (30, 0, .50, .66)]) + suor(.46, .36), **BAIXA)
p('p04', 'f01:parar-0.04', **B1(1.0, 1.04, .5, .8), **BAIXA)
# f02  É sério! Aconteceu em mil quinhentos e dezoito.
p('p05', 'f02', **OC(1.0), bonecos=al(.46, .42, .62, onda(1.6, 1), pisca=[(.60, .76)]), **BAIXA)
p('p06', 'f02:aconteceu-0.04', **TOR(1.0, 1.06, .5, .4), **BAIXA)
p('p07', 'f02:mil-0.04', **AZ(1.0), bonecos=[raios(.463, .46, .9)] + placa('pl_1518', .84, .46) + luzes([(.15, .34, .34, .16), (.80, .58, .55, .14)]), **BAIXA)
# f03  Estrasburgo, verão. A dona Troffea sai de casa… e dança. Sem música, sem festa, sem motivo!
p('p08', 'f03', **RUA(1.0, 1.05, .4, .6), **BAIXA)
p('p09', 'f03:a-0.04', **RUA(1.25, 1.28, .8, .8), bonecos=mu(lambda u: -.25 + .71 * chega(0, .5)(u), soma(.42, bate(-.006, 3)), .74, onda(1.2, 1.5), pisca=[(.72, .84)]), **BAIXA)
p('p10', 'f03:casa-0.04', **AZ(1.0), bonecos=mu(.46, .42, 1.0, olhar=[(20, 0, .1, .3)]), **BAIXA)
p('p11', 'f03:dança-0.12', **VE(1.0), bonecos=dan('rosa', .46, .47, .46, 0, 1), **BAIXA)
p('p12', 'f03:sem-0.04', **OC(1.0), bonecos=al(.46, lambda u: .43 + 1.2 * suave(.5, 1)(u) ** 1.5, .60), **BAIXA)
p('p13', 'f03:sem#2-0.04', **AZ(1.0), bonecos=mesa(.58) + vela(.46, .59, .20) + fumaca(.46, .37, .35), **BAIXA)
p('p14', 'f03:sem#3-0.04', **CL(1.0), bonecos=placa('pl_por', .60, .46), **BAIXA)
# f04  O marido mandou parar. Ela dançou por dias!
p('p15', 'f04', **VE(1.0), bonecos=ma(.46, .42, .74, olhar=[(18, 0, .30, .50)], pisca=[(.76, .90)]), **BAIXA)
p('p16', 'f04:parar-0.06', **OC(1.0), bonecos=ma(.46, .37, .58) + placa('pl_pare', .66, .595, .02), **BAIXA)
p('p17', 'f04:ela-0.04', **RUA(1.0), bonecos=mu(.62, .42, .74, onda(2.2, 1.5), pisca=[(.4, .55)]) + placa('pl_dia', .40, .40, .10, x=.24), **BAIXA)
p('p18', 'f04:dias-0.04', **RUA(1.0), bonecos=mu(.62, .42, .74, onda(2.2, 1.)) + suor(.62, .34) + placa('pl_dia6', .40, .40, 0, 4, x=.24), **BAIXA)
# f05  Numa semana, já eram mais de trinta. Em um mês… falam em quatrocentas pessoas!
p('p19', 'f05', **RUA(1.0), bonecos=dan('par', .28, .47, .38) + dan('gorro', .68, .48, .38, .4), **BAIXA)
p('p20', 'f05:mais-0.04', **AZ(1.0), bonecos=[raios(.463, .46, .9)] + placa('pl_30', .80, .46), **BAIXA)
p('p21', 'f05:em-0.04', **B3(1.0, 1.04, .5, .7), **BAIXA)
p('p22', 'f05:falam-0.04', **B2(1.0, 1.04, .5, .7), **BAIXA)
p('p23', 'f05:quatrocentas-0.04', **OC(1.0), bonecos=[raios(.463, .40, .9)] + placa('pl_400', .70, .335) + dan('casal', .20, .600, .29, 0, 3) + dan('rosa', .53, .600, .29, .3, 3) + dan('gorro', .80, .600, .29, .6, 3), **BAIXA)
# f06  A prefeitura chamou os médicos. O diagnóstico? Sangue quente demais!
p('p24', 'f06', **VE(1.0), bonecos=pr(.46, .40, .74, pisca=[(.55, .72)]) + suor(.46, .35), **BAIXA)
p('p25', 'f06:médicos-0.12', **CL(1.0), bonecos=do(.70, SOBE(.02, .37), .44) + me(.27, SOBE(.14, .40), .46, olhar=[(14, 0, .6, .75)]) + mesa(.62), **BAIXA)
p('p26', 'f06:o-0.04', **AZ(1.0), bonecos=me(.46, .43, .95, olhar=[(-14, 0, .10, .3), (26, 0, .55, .75)]), **BAIXA)
def fogo(n=8): return troca(['chama0', 'chama1', 'chama2'], n, lambda m, a, b: solta(m, .46, .29, .11, 0, pivo=(.5, .92), sombra=0, some=1, de=a, fim=b)) + troca(['chama1', 'chama2', 'chama0'], n, lambda m, a, b: solta(m, .35, .315, .08, 0, pivo=(.5, .92), sombra=0, some=1, de=a, fim=b)) + troca(['chama2', 'chama0', 'chama1'], n, lambda m, a, b: solta(m, .57, .315, .08, 0, pivo=(.5, .92), sombra=0, some=1, de=a, fim=b))
p('p27', 'f06:sangue-0.04', **OC(1.0), bonecos=mu(.46, .43, .74, pisca=[(.60, .74)]) + fogo() + suor(.46, .40) + [carimba('quente', .463, .628, .132, -4, .45)], **BAIXA)
# f07  E o remédio… era dançar mais!
p('p28', 'f07', **VE(1.0), bonecos=do(.46, .40, .80, olhar=[(-26, 0, .35, .60)], pisca=[(.75, .88)]), **BAIXA)
p('p29', 'f07:era-0.06', **CL(1.0), bonecos=[raios(.463, .46, .95), larga('receita', .463, soma(.465, cai(0, .34)), .64, -3, sombra=.5)], **BAIXA)
p('p30', 'f07:mais-0.04', **AZ(1.0), bonecos=dan('par', .46, .48, .46) + festa(), **BAIXA)
# f08  Aí montaram palco na feira… e contrataram uma banda!
p('p31', 'f08', **PRA(1.0), bonecos=[larga('tablado', .5, soma(.80, cai(.10, .45, -1.1)), 1.08, sombra=.45)], **BAIXA)
p('p32', 'f08:e-0.04', **AZ(1.0), bonecos=ga(.42, .40, .72, onda(1.8, 1.5)), **BAIXA)
p('p33', 'f08:banda-0.25', **OC(1.0), bonecos=al(.70, SOBE(0, .37), .38, onda(2, 1.5)) + ga(.25, SOBE(.08, .40), .42, onda(2, 1.5, .5)) + palco(.60) + festa(), **BAIXA)
# f09  Adivinha? Quem tava só olhando… caiu na dança também!
p('p34', 'f09', **VE(1.0), bonecos=al(.46, .42, .85, olhar=[(-18, 8, .1, .25)], pisca=[(.6, .8)]), **BAIXA)
p('p35', 'f09:quem-0.04', **TAV(1.0, 1.05, .5, .3), **BAIXA)
p('p36', 'f09:olhando-0.12', **CL(1.0), bonecos=pr(.70, .37, .46, olhar=[(-20, 0, .1, .3), (30, 0, .55, .75)]) + ma(.27, .40, .42, olhar=[(24, 0, .1, .3), (-36, 0, .55, .75)]) + mesa(.60), **BAIXA)
p('p37', 'f09:caiu-0.04', **AZ(1.0), bonecos=dan('homem', .27, .46, .40) + dan('gorro', .68, .46, .38, .4) + palco(.63), **BAIXA)
p('p38', 'f09:também-0.25', **B2(1.0), bonecos=[carimba('errado', .463, .50, .150, -6, .12)], **BAIXA)
# f10  Aí bateu o desespero. Derrubaram o palco, proibiram a música… e botaram os piores numa carroça!
p('p39', 'f10', **OC(1.0), bonecos=pr(.46, .42, 1.05, olhar=[(-18, 0, .1, .2), (36, 0, .35, .5), (-18, 0, .7, .8)]) + suor(.46, .36), **BAIXA)
p('p40', 'f10:derrubaram-0.04', **PRA(1.0), bonecos=[larga('tablado', .5, lambda u: .52 + .95 * suave(.35, 1)(u) ** 2, .92, lambda u: 26 * suave(.12, .8)(u), sombra=.45)] + fumaca(.25, .62, .35, .2) + fumaca(.70, .64, .45, .2, 'fum1'), **BAIXA)
p('p41', 'f10:proibiram-0.04', **CL(1.0), bonecos=placa('pl_proib', .84, .46), **BAIXA)
p('p42', 'f10:e-0.04', **VE(1.0), bonecos=dan('rosa', soma(.46, reta(-.10, .10)), .47, .44, 0, 3), **BAIXA)
def viagem(a, b): X = reta(a, b); return dan('par', soma(X, -.24), .425, .26, 0, 3) + dan('casal', soma(X, .02), .43, .25, .3, 3) + dan('gorro', soma(X, .27), .43, .25, .6, 3) + carro(X, .565)
p('p43', 'f10:numa-0.04', **RUA(1.0), bonecos=viagem(.40, .52), **BAIXA)
# f11  Três dias de viagem, até um santuário. Lá, ganharam sapatos vermelhos… com água benta!
p('p44', 'f11', **OC(1.0), bonecos=viagem(.30, .64), **BAIXA)
p('p45', 'f11:até-0.04', **TOR(1.05, 1.0, .5, .3), bonecos=luzes([(.52, .30, .3, .2)]), **BAIXA)
p('p46', 'f11:lá-0.04', **VE(1.0), bonecos=mu(.46, .42, .80, olhar=[(0, 16, .3, .5)], pisca=[(.75, .88)]), **BAIXA)
p('p47', 'f11:sapatos-0.12', **AZ(1.0), bonecos=[raios(.463, .47, 1.), larga('sapato', .463, soma(.475, cai(0, .26)), .66, onda(2, 1), sombra=.5)] + luzes([(.16, .34, .4, .18), (.80, .40, .6, .16)]), **BAIXA)
p('p48', 'f11:com-0.04', **CL(1.0), bonecos=[larga('sapato', .463, .50, .62, 0, sombra=.5)] + lagrimas([(x, .26, y, t, a, .32) for x, y, t, a in ((.30, .56, .05, .0), (.58, .52, .055, .14), (.44, .50, .05, .28), (.66, .58, .05, .42), (.34, .54, .055, .55))]), **BAIXA)
# f12  E não é que a dança foi parando?
p('p49', 'f12', **OC(1.0), bonecos=mu(.46, .42, .95, lambda u: 2.2 * math.sin(9 * u) * (1 - u) ** 2, pisca=[(.55, .85)]), **BAIXA)
# f13  Por que aconteceu? Ninguém sabe ao certo. O palpite mais aceito: muita fome, muito medo… e o corpo surtou.
p('p50', 'f13', **AZ(1.0), bonecos=[raios(.463, .46, .9)] + placa('pl_por', .60, .46), **BAIXA)
p('p51', 'f13:ninguém-0.04', **VE(1.0), bonecos=do(.70, .37, .46, olhar=[(-26, 0, .2, .4)], pisca=[(.7, .85)]) + me(.27, .40, .47, olhar=[(18, 0, .2, .4)]) + mesa(.62), **BAIXA)
p('p52', 'f13:o-0.04', **B3(1.0, 1.04, .5, .6), **BAIXA)
p('p53', 'f13:muita-0.04', **OC(1.0), bonecos=mu(.46, .40, .62, olhar=[(0, 18, .2, .4)], pisca=[(.7, .85)]) + mesa(.60), **BAIXA)
p('p54', 'f13:muito-0.04', **TOR(1.3, 1.36, .3, .1, clareia=.75), bonecos=mu(.46, .43, 1.12, olhar=[(-16, 0, .05, .14), (32, 0, .30, .42), (-32, 0, .58, .70)]) + suor(.46, .36), **BAIXA)
p('p55', 'f13:e-0.04', **AZ(1.0), bonecos=[solta('clarao', .463, .47, lambda u: .60 * mola(0, .2, .2, 1)(u), reta(0, 10), sombra=0)] + dan('par', .46, .47, .40, 0, 3), **BAIXA)
# f14  E você: ficava só olhando… ou caía na dança?
p('p56', 'f14', **VE(1.0), bonecos=ma(.46, .44, .74, pisca=[(.5, .7)]), **BAIXA)
p('p57', 'f14:só-0.10', **OC(1.0), bonecos=pr(.70, .39, .46, olhar=[(-20, 0, .15, .35)]) + ma(.27, .42, .42, olhar=[(24, 0, .15, .35)], pisca=[(.7, .85)]) + mesa(.62), **BAIXA)
p('p58', 'f14:ou-0.05', **RUA(1.0), bonecos=mu(.46, .42, .80, onda(1.6, 2), olhar=[(16, 0, .1, .2)], pisca=[(.45, .52), (.86, .92)]) + dan('gorro', .20, .89, .18, 0, 7) + dan('rosa', .72, .89, .18, .5, 7) + festa(), **BAIXA)
fecha(['-f01:e'])          # a legenda começa quando a faixa sai e vai até o fim

# som
no = momentos(); t_ = lambda q: [toc(no(a, b), db) for a, b, db in q]; p_ = lambda q: [pop(no(a, b), db) for a, b, db in q]
FX = [*p_([('p02', .05, -12), ('p05', .05, -9), ('p09', .10, -11), ('p17', .30, -10), ('p24', .06, -12), ('p25', .10, -9), ('p25', .24, -9), ('p33', .10, -9), ('p33', .22, -9), ('p34', .06, -10), ('p46', .40, -11), ('p50', .06, -9), ('p53', .30, -12), ('p56', .05, -9)]),
      *t_([('p07', .22, -3), ('p14', .22, -5), ('p16', .24, -2), ('p17', .32, -7), ('p18', .22, -4), ('p20', .22, -4), ('p23', .22, -3), ('p27', .52, -1), ('p29', .34, -5), ('p31', .55, 0), ('p38', .30, -1), ('p40', .75, 0), ('p41', .22, -1), ('p47', .26, -4), ('p30', .2, -11), ('p30', .7, -11), ('p37', .25, -8), ('p37', .75, -8), ('p42', .3, -10), ('p42', .7, -10), ('p43', .3, -9), ('p43', .7, -9), ('p58', .12, -10), ('p58', .37, -10), ('p58', .62, -10), ('p58', .87, -10)]),
      *[sino(no(a, b), db) for a, b, db in (('p06', .10, -11), ('p45', .15, -7), ('p47', .42, -11), ('p49', .60, -12))], *[vento(no(a, b), db) for a, b, db in (('p12', .55, -10), ('p13', .35, -13), ('p27', .05, -12), ('p44', .10, -13))],
      *[fx('gole.ogg', 3.12, no('p48', b), -12, .22, .1, .02) for b in (.3, .6)], fx('trovao.ogg', 0, no('p54', .02), -12, 1.2, .5, .1)]
trilha('rei-da-montanha.mp3', [148.0, 'f14:dança'], FX)
