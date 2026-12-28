"""Portão de qualidade do motor de cinema. Nada é entregue sem passar aqui.

uso: $M conferir.py <pasta> <video.mp4> [--previa]
Mede formato, gancho, ritmo, fala, som, tique-taque, tela parada ou preta e texto fora da área segura dos três apps.
Grava saida/conferir.json, saida/conferir.jpg (um quadro por plano, com as áreas dos botões em vermelho) e saida/abertura.jpg (os 3 primeiros segundos).
"""
import difflib, json, pathlib, re, subprocess, sys, unicodedata
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from montar import tabela, faixa_tarde, grupos, momento, cartela, Legenda, FPS, W, H
from palco import exageros
import casa
P = pathlib.Path(sys.argv[1]).resolve(); V = P / 'saida' / sys.argv[2]; previa = '--previa' in sys.argv
ZONAS = [(0, 0, W, 150), (925, 760, W - 925, 760), (0, 1500, W, 420)]           # topo, botões e legenda dos apps (TikTok, Reels e Shorts somados)
R, T, M = tabela(P); D = T['duracao']; ok, r = [], {}


def nota(nome, passou, valor, grave=True): ok.append(passou or not grave); r[nome] = {'ok': bool(passou), 'valor': valor}; print(('ok   ' if passou else ('ERRO ' if grave else 'aviso')), nome + ':', valor)


def sh(*a): return subprocess.run(a, capture_output=True, text=True)


# formato
i = json.loads(sh('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,pix_fmt:format=duration,bit_rate,size', '-of', 'json', str(V)).stdout); v = next(s for s in i['streams'] if s['codec_type'] == 'video'); dur = float(i['format']['duration'])
nota('formato', (v['width'], v['height'], v['pix_fmt']) == (W, H, 'yuv420p'), f"{v['width']}x{v['height']} {v['r_frame_rate']} q/s, {int(i['format']['bit_rate']) / 1e6:.1f} Mbps, {int(i['format']['size']) / 1e6:.0f} MB")
nota('duração', 60 <= dur <= 90 or previa, f'{dur:.1f} s')
# gancho e ritmo
pal = [p for f in T['falas'] for p in f['palavras'] if p['t'] < D]; pl = [(p['q1'] - p['q0']) / FPS for p in M['planos']]; no10 = sum(1 for p in M['planos'] if p['q0'] / FPS < 10)
nota('voz entra logo', pal[0]['t'] <= .35, f"{pal[0]['t']:.2f} s"); nota('título no primeiro quadro', any(c['de'] == 0 for c in M['cartelas']), 'sim' if any(c['de'] == 0 for c in M['cartelas']) else 'não')
ft_ = faixa_tarde(T, M); nota('faixa só na abertura', not ft_, ft_ or 'sim')
nota('primeiro corte', pl[0] <= 2.2, f'{pl[0]:.2f} s'); nota('planos nos primeiros 10 s', no10 >= 5, no10); nota('ritmo', np.mean(pl) <= 2.3 and max(pl) <= 4.2, f'{len(pl)} planos, média {np.mean(pl):.2f} s, maior {max(pl):.2f} s')
nota('palavras por minuto', 150 <= len(pal) / D * 60 <= 235, round(len(pal) / D * 60)); buraco = max([b['t'] - (a['t'] + a['d']) for a, b in zip(pal, pal[1:])]); nota('maior silêncio entre palavras', buraco <= 1.3, f'{buraco:.2f} s')
bat = [(p['id'], p['bate'][1], p['erro']) for p in M['planos'] if 'erro' in p]; nota('batidas na palavra', all(abs(x[2]) <= .16 for x in bat), [x for x in bat if abs(x[2]) > .16] or f'{len(bat)} no lugar')
len_ = [(p['id'], p['vel']) for p in M['planos'] if p.get('vel', 1) < .985]; nota('cena tem tempo para o plano', all(v >= .7 for _, v in len_), len_ or 'todas em velocidade normal')
# movimento leve: nada que inche, torça ou ondule a pintura, e nenhum zoom forte
exg = exageros(M['planos']); nota('movimento leve', not exg, exg[:8] or 'sem distorção')
# tela preta, parada
bw = sh('ffmpeg', '-hide_banner', '-i', str(V), '-vf', 'scale=270:480,blackdetect=d=0.35:pix_th=0.05:pic_th=0.98,freezedetect=n=0.0008:d=1.2', '-an', '-f', 'null', '-').stderr
pretos = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', bw); nota('tela preta', all(float(b) - float(a) < 1.0 for a, b in pretos), pretos or 'nenhuma'); par = re.findall(r'freeze_start: ([\d.]+)', bw); nota('imagem parada', not par, par or 'nenhuma', False)
# abertura clara: tela preta nos 3 primeiros segundos faz a pessoa sair mais cedo
ab = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-t', '3', '-i', str(V), '-vf', 'fps=2,scale=54:96', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).reshape(-1, 96, 54, 3) / 255; esc = 100 * float((ab @ [.2126, .7152, .0722] < .12).mean()); nota('abertura clara', esc <= 20, f'{esc:.0f}% de tela preta nos 3 primeiros segundos', False)
# som
e = sh('ffmpeg', '-hide_banner', '-nostats', '-i', str(V), '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr; I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]); nota('volume', -15.5 <= I <= -12.5 and pk <= -.5, f'{I} LUFS, pico {pk} dB')
a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(V), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, 'float32'); q = np.array([np.sqrt(np.mean(a[k:k + 1600] ** 2)) for k in range(0, len(a) - 1600, 1600)]); db = 20 * np.log10(q + 1e-7)
mudo = [round(k * .1, 1) for k in range(len(db) - 14) if (db[k:k + 5] < -48).all()]; nota('som nunca some', not mudo, mudo[:5] or 'contínuo')
m = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(casa.achar_som(P, json.loads((P / 'som.json').read_text())['musica']['arquivo'])), '-af', 'highpass=f=3000', '-f', 'f32le', '-ac', '1', '-ar', '8000', '-'], capture_output=True).stdout, 'float32')
en = np.abs(m[:len(m) // 80 * 80]).reshape(-1, 80).max(1); dd = np.maximum(0, np.diff(en)); dd = (dd - dd.mean()) / (dd.std() + 1e-9); ac = np.correlate(dd, dd, 'full')[len(dd) - 1:]; ac /= ac[0]; tique = max(float(ac[k]) for k in (98, 99, 100, 101, 102)); nota('tique-taque de 1 s na trilha', tique < .45, round(tique, 2))
# a fala se entende por cima do som?
mod = casa.modelo(); LG = R.get('idioma', 'pt'); w16 = P / 'saida/_w16.wav'; sh('ffmpeg', '-v', 'error', '-y', '-i', str(V), '-ar', '16000', '-ac', '1', str(w16)); ouv = sh('whisper-cli', '-m', str(mod), '-l', LG, '-nt', '-np', '-f', str(w16)).stdout.strip(); w16.unlink()
NUM = {'2': 'dois', '3': 'tres', '18': 'dezoito', 'xviii': 'dezoito', 'iii': 'terceiro', '83': 'oitenta e tres', '1': 'um'}
lim = lambda s: ' '.join(NUM.get(x, x) for x in re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')).split()).split()
esp = lim(' '.join(f['fala'] for f in T['falas'] if f['fim'] <= D + .05)); sim = difflib.SequenceMatcher(None, esp, lim(ouv)).ratio()
if sim < .88:      # o Whisper às vezes pula um trecho inteiro do vídeo longo: ouve de novo em pedaços de uns 12 s, cortados entre as falas
    from concurrent.futures import ThreadPoolExecutor
    F = [f for f in T['falas'] if f['fim'] <= D + .05]; G = [[]]
    for f in F: (G.append([f]) if G[-1] and f['fim'] - G[-1][0]['ini'] > 12 else G[-1].append(f))
    def pedaco(g):
        a = P / f"saida/_p{g[0]['id']}.wav"; sh('ffmpeg', '-v', 'error', '-y', '-ss', f"{max(0, g[0]['ini'] - .12):.2f}", '-t', f"{g[-1]['fim'] - g[0]['ini'] + .3:.2f}", '-i', str(V), '-ar', '16000', '-ac', '1', '-af', 'apad=pad_dur=0.4', str(a)); o = sh('whisper-cli', '-m', str(mod), '-l', LG, '-t', '3', '-nt', '-np', '-f', str(a)).stdout.strip(); a.unlink(); return o
    with ThreadPoolExecutor(3) as x: ouv2 = ' '.join(x.map(pedaco, G))
    s2 = difflib.SequenceMatcher(None, esp, lim(ouv2)).ratio(); sim, ouv = max((sim, ouv), (s2, ouv2))
nota('fala entendida pelo Whisper', sim >= .88, f'{sim:.0%}'); r['ouvido'] = ouv
# texto dentro da área segura
G = grupos(R, T, M); L = Legenda(G); fora = []
for k, g in enumerate(G):
    if g['ini'] > D: continue
    for im, x, y, t in L._monta(k):
        mg = int(L.px * .45); b = (x + mg, y + mg, x + im.width - mg, y + im.height - mg)
        if b[0] < 60 or b[2] > 925 or b[3] > 1500: fora.append((' '.join(p[0] for p in g['pal']), [round(c) for c in b]))
nota('legenda dentro da área segura', not fora, fora or 'toda')
dup = [round(k / FPS, 2) for k in range(int(D * FPS)) if sum(g['ini'] - .03 <= k / FPS < g['fim'] for g in G) > 1]; nota('uma legenda por vez', not dup, dup[:6] or 'sim')
olho = casa.programa          # programinhas do Vision do macOS


# (letreiro de um caractere só, como uma contagem 1, 2, 3, fica de fora: o Vision não lê dígito solto; confira no olho)
# título, datas e escolha final: o Vision lê a tela e tem de achar cada linha escrita (pega palavra em cima de palavra)
junto = lambda s: ''.join(lim(s)); car = []
for k, c in enumerate(M['cartelas']):
    t0 = 0 if c['de'] == 0 else momento(T, c['de']) - .03; t1 = min(D, momento(T, c['ate']) if c.get('ate') is not None else D)
    if t1 - t0 > .2: car.append((k, 0 if t0 == 0 else min(t0 + c.get('entra', .12) + .15, (t0 + t1) / 2), [' '.join(w[0] for w in l) for l in c.get('linhas', []) if len(junto(' '.join(w[0] for w in l))) > 2 and len(' '.join(w[0] for w in l).strip()) > 1]))
fts = [P / f'saida/_c{k}.png' for k, _, _ in car]
for (k, t, _), f in zip(car, fts): sh('ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', str(V), '-frames:v', '1', str(f))
lido = sh(str(olho('ler_texto')), *map(str, fts)).stdout.splitlines(); ruim = []
for (k, t, ls), o in zip(car, lido): ruim += [(round(t, 2), l, o) for l in ls if max((difflib.SequenceMatcher(None, junto(l), junto(x)).ratio() for x in o.split(' | ')), default=0) < .75]
for f in fts: f.unlink(missing_ok=True)
nota('letreiros legíveis', len(lido) == len(car) and not ruim, ruim or f'{len(car)} lidos')
longe = []
for c in M['cartelas']:
    if 'linhas' not in c: continue       # número que dispara ("conta"): posição conferida no olho, pelo conferir.jpg
    x0, y0, x1, y1 = cartela([[tuple([w[0], w[1], (255, 255, 255)] + ([w[3]] if len(w) > 3 else [])) for w in l] for l in c['linhas']], c['x'], c['y'], c.get('alinha', 'esq'), c.get('leading', .9)).getchannel('A').point(lambda v: 255 if v > 200 else 0).getbbox()
    if x0 < 50 or y0 < 150 or y1 > 1500 or (x1 > 925 and y1 > 760): longe.append((c['linhas'][0][0][0], [x0, y0, x1, y1]))
nota('letreiros fora dos botões dos apps', not longe, longe or 'todos')
# legenda por cima de rosto (olhos à boca)
bin_ = olho('rostos')
cx = {}
for k, g in enumerate(G):
    m = min(g['pal'][-1][1] + .08, D - .1)
    if g['ini'] < D - .15:
        z = [(x + L.px * .45, y + L.px * .45, x + im.width - L.px * .45, y + im.height - L.px * .45) for im, x, y, t in L._monta(k)]; cx[round(m, 2)] = (' '.join(p[0] for p in g['pal']), (min(q[0] for q in z), min(q[1] for q in z), max(q[2] for q in z), max(q[3] for q in z)))
ts = sorted(cx); par_ = [subprocess.Popen([str(bin_), str(V)] + [f'{t:.2f}' for t in ts[k::3]], stdout=subprocess.PIPE, text=True) for k in range(3)]; sobre = []
for l in ''.join(x.communicate()[0] for x in par_).splitlines():
    o = json.loads(l); txt, (x0, y0, x1, y1) = cx[round(o['t'], 2)]
    for fx, fy, fw, fh in o['rostos']:
        a_, b_, c_, d_ = fx + fw * .12, fy + fh * .22, fx + fw * .88, fy + fh * .97; ar = max(0, min(x1, c_) - max(x0, a_)) * max(0, min(y1, d_) - max(y0, b_))
        if ar > .10 * (y1 - y0) * min(x1 - x0, c_ - a_): sobre.append((o['t'], txt))
nota('legenda longe dos rostos', not sobre, sorted(set(sobre)) or f'{len(ts)} legendas olhadas')
# faixa preta embaixo: a cena tem de encher a tela
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(V), '-vf', 'scale=68:120:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout; f = np.frombuffer(b, 'uint8').reshape(-1, 120, 68); vazio = []
for p in M['planos']:          # preto puro em mais da metade da faixa de baixo, com o meio da tela claro (cena toda escura não conta)
    z = f[p['q0']:p['q1']]
    if len(z) and (z[:, 96:] < 4).mean() > .5 and z[:, 30:90].mean() > 40: vazio.append(p['id'])
nota('rodapé preto', not vazio, vazio or 'nenhum', False)
# tira dos primeiros 3 s, a cada 0,25 s: é aqui que a pessoa decide ficar ou passar
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(V), '-t', '3', '-vf', 'fps=4,scale=324:576', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; n = len(b) // (324 * 576 * 3); F = Image.new('RGB', (6 * 328, -(-n // 6) * 580), '#111')
for k in range(n): F.paste(Image.frombytes('RGB', (324, 576), b[k * 324 * 576 * 3:(k + 1) * 324 * 576 * 3]), (k % 6 * 328, k // 6 * 580))
F.save(P / 'saida/abertura.jpg', quality=88)
# folha com um quadro por plano
c = 9; lw = 214; lh = 380; F = Image.new('RGB', (c * (lw + 4), -(-len(M['planos']) // c) * (lh + 18)), '#111'); d = ImageDraw.Draw(F)
for k, p in enumerate(M['planos']):
    t = (p['q0'] + (p['q1'] - p['q0']) * .6) / FPS; b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(V), '-frames:v', '1', '-vf', f'scale={lw}:{lh}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    if len(b) != lw * lh * 3: continue
    im = Image.frombytes('RGB', (lw, lh), b).convert('RGBA'); z = Image.new('RGBA', im.size, (0, 0, 0, 0)); dz = ImageDraw.Draw(z)
    for zx, zy, zw, zh in ZONAS: dz.rectangle([zx * lw / W, zy * lh / H, (zx + zw) * lw / W, (zy + zh) * lh / H], fill=(255, 40, 40, 46))
    x, y = k % c * (lw + 4), k // c * (lh + 18); F.paste(Image.alpha_composite(im, z).convert('RGB'), (x, y + 16)); d.text((x + 3, y + 2), f"{p['id']} {t:.1f}s", fill='#d9a441')
F.save(P / 'saida/conferir.jpg', quality=88); r['aprovado'] = all(ok); (P / 'saida/conferir.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)); print('APROVADO' if all(ok) else 'REPROVADO')
