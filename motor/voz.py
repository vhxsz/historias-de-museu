"""Narração do motor de cinema, com o tempo de cada palavra. O padrão é uma leitura atuada pronta ("arquivo"); as vozes do Edge servem só de rascunho.

uso:  $M voz <pasta>
lê <pasta>/roteiro.json e grava <pasta>/voz/voz.wav e <pasta>/voz/tempo.json

Cada fala do roteiro: id, fala, tom (muda só a energia, nunca a voz), pausa (segundos depois da fala).
A voz fica em "voz" no roteiro.json: {"voz": "en-US-BrianMultilingualNeural", "velocidade": 14, "tom": 0, "inteiro": true}.
"inteiro" lê por blocos de história, para a entonação seguir o assunto, e só depois separa as falas e ajusta as pausas.
"arquivo": "voz/leitura.mp3" usa uma leitura pronta (voz atuada ou gravação), com as palavras em voz/leitura.json; "ritmo": 1.1 acelera 10%; "aperta": 0.16 encurta os silêncios internos; "piso": 4 levanta os cochichos até 4 dB abaixo das outras falas; "folga": 0.2 soma um respiro à pausa de cada fala (o manha.py acerta sozinho para o vídeo passar de 1 minuto).
"""
import asyncio, hashlib, json, pathlib, subprocess, sys
import numpy as np

SR = 48000
VOZ = {'voz': 'pt-BR-AntonioNeural', 'velocidade': 22, 'tom': 4}
TONS = {'normal': (0, 0), 'gancho': (2, 3), 'segredo': (-3, -3), 'seco': (-6, -4), 'espanto': (3, 7), 'ironia': (1, 3), 'convite': (0, 5)}
from casa import CASA; CACHE = CASA / 'voz'


async def falar(texto, vel, tom, mp3):
    import edge_tts
    c = edge_tts.Communicate(texto, VOZ['voz'], rate=f'{vel:+d}%', pitch=f'{tom:+d}Hz', boundary='WordBoundary')
    pal = []
    with open(mp3, 'wb') as fh:
        async for ch in c.stream():
            if ch['type'] == 'audio': fh.write(ch['data'])
            elif ch['type'] == 'WordBoundary': pal.append({'t': ch['offset'] / 1e7, 'd': ch['duration'] / 1e7, 'p': ch['text']})
    return pal


async def uma(f):
    dv, dt = TONS[f.get('tom', 'normal')]; vel, tom = VOZ['velocidade'] + dv + f.get('vel', 0), VOZ['tom'] + dt
    texto = f.get('dizer', f['fala'])            # 'dizer' = como a voz deve ler, quando for diferente da legenda
    h = hashlib.sha1(json.dumps([texto, VOZ['voz'], vel, tom]).encode()).hexdigest()[:18]
    mp3, js = CACHE / f'{h}.mp3', CACHE / f'{h}.json'
    if not (mp3.exists() and js.exists()):
        for t in range(4):
            try: pal = await falar(texto, vel, tom, mp3); break
            except Exception:
                if t == 3: raise
                await asyncio.sleep(2 + 3 * t)
        js.write_text(json.dumps(pal, ensure_ascii=False))
    return mp3, json.loads(js.read_text())


async def leitura(R):
    """lê por blocos de história (2 a 4 frases), para a entonação seguir o assunto; devolve (audio, palavras)"""
    c = R['voz']
    if c.get('arquivo'):        # leitura pronta (voz atuada ou gravação de pessoa); "ritmo" 1.1 = 10% mais rápida, sem mudar o tom
        a = pathlib.Path(sys.argv[1]) / c['arquivo']; r = c.get('ritmo', 1)
        y, pal = ler(a, f'loudnorm=I=-18:TP=-2:LRA=20,atempo={r}'), [{**p, 't': p['t'] / r, 'd': p['d'] / r} for p in json.loads(a.with_suffix('.json').read_text())]
        return apertar(y, pal, c['aperta']) if c.get('aperta') else (y, pal)
    import edge_tts
    blocos, n = [[]], 0
    for f in R['falas']:
        t = f.get('dizer', f['fala']); blocos[-1].append(t); n += len(t.split())
        if (n >= c.get('bloco', 24) or f.get('fecha')) and t.rstrip()[-1] in '.!?': blocos.append([]); n = 0
    async def pedir(texto, mp3):
        g = edge_tts.Communicate(texto, c['voz'], rate=f"{c.get('velocidade', 0):+d}%", pitch=f"{c.get('tom', 0):+d}Hz", boundary='WordBoundary', connect_timeout=8, receive_timeout=12); pal = []; b = b''
        async for ch in g.stream():
            if ch['type'] == 'audio': b += ch['data']
            elif ch['type'] == 'WordBoundary': pal.append({'t': ch['offset'] / 1e7, 'd': ch['duration'] / 1e7, 'p': ch['text']})
        if not pal: raise RuntimeError('veio sem palavras')
        mp3.write_bytes(b); return pal
    y, pal, t0 = [], [], 0.0
    for b in [x for x in blocos if x]:
        texto = ' '.join(b); h = hashlib.sha1(json.dumps([texto, c['voz'], c.get('velocidade', 0), c.get('tom', 0)]).encode()).hexdigest()[:18]; mp3, js = CACHE / f'{h}.mp3', CACHE / f'{h}.json'
        for t in range(7):          # o serviço às vezes derruba a conexão: tenta de novo, nunca duas ao mesmo tempo
            if js.exists(): break
            try: js.write_text(json.dumps(await asyncio.wait_for(pedir(texto, mp3), 25), ensure_ascii=False))
            except Exception as e:
                if t == 6: raise SystemExit(f"a voz não respondeu em \"{texto[:40]}…\": {type(e).__name__}. Rode de novo: os blocos prontos ficam guardados.")
                await asyncio.sleep(1 + 2 * t)
        a = ler(mp3); pal += [{**w, 't': w['t'] + t0} for w in json.loads(js.read_text())]; y.append(a); t0 += len(a) / SR
    return np.concatenate(y), pal


def apertar(y, pal, alvo):
    """encurta os silêncios de dentro da leitura (respiração e risada ficam): sobra "alvo" segundos mais 30% do que passava disso"""
    n = SR // 100; e = np.sqrt(np.convolve(y ** 2, np.ones(n) / n, 'same'))[::n]; q = np.r_[0, (e < e.max() * .012).astype(int), 0]; d = np.diff(q); tira = []
    for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if (b - a) / 100 > alvo: s = ((b - a) / 100 - alvo) * .7; m = (a + b) / 200; tira.append((m - s / 2, m + s / 2))
    out, k, f = [], 0, int(.004 * SR); r = np.linspace(0, 1, f, dtype='float32')
    for a, b in tira:
        i, j = int(a * SR), int(b * SR); x = y[k:i].copy()
        if len(x) > f: x[-f:] = x[-f:] * (1 - r) + y[j - f:j] * r
        out.append(x); k = j
    out.append(y[k:]); fora = lambda t: sum(max(0, min(t, b) - a) for a, b in tira if t > a)
    return np.concatenate(out), [{**p, 't': p['t'] - fora(p['t']), 'd': max(.03, p['d'] - (fora(p['t'] + p['d']) - fora(p['t'])))} for p in pal]


def separar(R, y, pal):
    """corta a leitura inteira fala por fala, no ponto mais quieto entre uma e outra"""
    n = [len(f.get('dizer', f['fala']).split()) for f in R['falas']]
    if sum(n) != len(pal): raise SystemExit(f'a leitura tem {len(pal)} palavras e o roteiro {sum(n)}: confira números e siglas')
    e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, 'same')); k = 0; ini = []; fim = []
    for m in n: ini.append(pal[k]['t']); fim.append(pal[k + m - 1]['t'] + pal[k + m - 1]['d']); k += m
    cortes = [max(0, ini[0] - .15)]
    for a, b in zip(fim, ini[1:]):
        i0, i1 = int(max(0, a - .06) * SR), int(max(b + .02, a + .02) * SR); z = e[i0:i1]; q = np.flatnonzero(z <= z.min() * 1.5 + 1e-5); cortes.append((i0 + int(q[len(q) // 2])) / SR)
    cortes.append(min(len(y) / SR, fim[-1] + .35)); out = []; k = 0
    for m, a, b in zip(n, cortes, cortes[1:]): out.append((y[int(a * SR):int(b * SR)].copy(), [{**p, 't': p['t'] - a} for p in pal[k:k + m]])); k += m
    return out


def ler(arq, filtro='anull'):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(arq), '-af', filtro, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], check=True, capture_output=True).stdout
    return np.frombuffer(b, dtype='float32').copy()


def main(pasta):
    pasta = pathlib.Path(pasta); R = json.loads((pasta / 'roteiro.json').read_text()); CACHE.mkdir(parents=True, exist_ok=True)
    async def tudo():
        s = asyncio.Semaphore(5)
        async def lim(f):
            async with s: return await uma(f)
        return await asyncio.gather(*[lim(f) for f in R['falas']])
    inteiro = R.get('voz', {}).get('inteiro') or R.get('voz', {}).get('arquivo')
    if inteiro: res = separar(R, *asyncio.run(leitura(R)))
    else: VOZ.update({k: v for k, v in R.get('voz', {}).items() if k in VOZ}); res = [(ler(m), p) for m, p in asyncio.run(tudo())]
    t = R.get('inicio', .12); out, partes = [], []
    for f, (a, pal) in zip(R['falas'], res):
        on = np.where(np.abs(a) > min(.01, .06 * np.abs(a).max()))[0]; c0 = max(0, on[0] - int(.01 * SR)); a = a[c0:on[-1] + int(.035 * SR)]
        r = np.sqrt(np.mean(a[np.abs(a) > .02] ** 2)); a = a * (.11 / r) ** (.6 if inteiro else 1)     # frases em volume parecido; na leitura inteira sobra a dinâmica natural
        fd = int(.006 * SR); a[:fd] *= np.linspace(0, 1, fd); a[-fd:] *= np.linspace(1, 0, fd); d = len(a) / SR
        out.append({'id': f['id'], 'fala': f['fala'], 'ini': round(t, 3), 'fim': round(t + d, 3), 'palavras': [{'p': p['p'], 't': round(t + p['t'] - c0 / SR, 3), 'd': round(p['d'], 3)} for p in pal]})
        partes.append((t, a)); t += d + f.get('pausa', .08) + (R.get('voz', {}).get('folga', 0) if len(out) > 1 else 0)      # o gancho não ganha folga
    if R.get('voz', {}).get('piso'):        # cochicho não some na caixa do celular: nenhuma fala fica mais de "piso" dB abaixo da mediana (sobe até 6 dB)
        niv = [20 * np.log10(np.percentile([np.sqrt(np.mean(a[i:i + 960] ** 2)) for i in range(0, max(1, len(a) - 960), 960)], 85) + 1e-9) for _, a in partes]; med = float(np.median(niv))
        partes = [(t0, np.tanh(a * 10 ** (min(6, max(0, med - R['voz']['piso'] - n)) / 20))) if n < med - R['voz']['piso'] else (t0, a) for (t0, a), n in zip(partes, niv)]
    D = round(out[-1]['fim'] + R.get('cauda', 1.2), 3); mix = np.zeros(int(D * SR), 'float32')
    for t0, a in partes:
        i = int(t0 * SR); a = a[:len(mix) - i]; mix[i:i + len(a)] += a
    (pasta / 'voz').mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s24le', str(pasta / 'voz/voz.wav')], input=mix.tobytes(), check=True)
    (pasta / 'voz/tempo.json').write_text(json.dumps({'duracao': D, 'falas': out}, ensure_ascii=False, indent=1))
    n = sum(len(f['fala'].split()) for f in R['falas'])
    print(f'{D:.1f} s, {n} palavras, {n / D * 60:.0f} por minuto')
    for f in out: print(f"{f['ini']:6.2f}-{f['fim']:6.2f}  {f['id']:4} {f['fala']}")


if __name__ == '__main__': main(sys.argv[1])
