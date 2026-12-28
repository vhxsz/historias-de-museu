"""Som do motor de cinema: narração + música contínua + som real de cada clipe + efeitos, em -14 LUFS.

uso: $M som.py <pasta>     lê som.json, montagem.json, voz/voz.wav e grava saida/som.wav
som.json: musica {arquivo, db, abaixa}, nativo {db}, efeitos [{arq, em, db, ini, dur, ent, sai}]
No montagem.json cada plano pode ter "som": {"db": -4} (ajuste), {"mudo": true}, {"cedo": 0.12} (o som entra antes da imagem).
"""
import json, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casa
from montar import tabela, momento, FPS
SR = 48000
db = lambda x: 10 ** (x / 20)


def ler(arq, ini=0, dur=None, af='anull', ac=2):
    a = ['ffmpeg', '-v', 'error', '-ss', f'{max(0, ini):.4f}'] + (['-t', f'{dur:.4f}'] if dur else []) + ['-i', str(arq), '-af', af, '-f', 'f32le', '-ac', str(ac), '-ar', str(SR), '-']
    b = subprocess.run(a, capture_output=True).stdout; return np.frombuffer(b, 'float32').reshape(-1, ac).copy()


def rms(x, piso=.002):
    m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x); v = x[m > piso]; return float(np.sqrt(np.mean(v ** 2))) if len(v) > 200 else 1e-6


def liso(e, at, rel):
    """envelope que desce em 'at' e sobe em 'rel' segundos (passo de 5 ms)"""
    p = int(.005 * SR); s = e[::p]; o = np.empty_like(s); k = s[0]; ka, kr = 1 - np.exp(-.005 / at), 1 - np.exp(-.005 / rel)
    for i, v in enumerate(s): k += (v - k) * (ka if v < k else kr); o[i] = k
    return np.interp(np.arange(len(e)), np.arange(len(o)) * p, o).astype('float32')


def borda(x, a, b):
    a, b = min(int(a * SR), len(x) // 2), min(int(b * SR), len(x) // 2)
    if a: x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None] ** 2
    if b: x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None] ** 2
    return x


def main():
    P = pathlib.Path(sys.argv[1]).resolve(); R, T, M = tabela(P)
    if T.get('estimado') or not (P / 'voz/voz.wav').exists(): sys.exit('PAREI: a voz ainda não foi gravada (tempo provisório)')
    C = json.loads((P / 'som.json').read_text()); D = T['duracao']; N = int(D * SR); poe = lambda dst, x, t: dst.__setitem__(slice(max(0, int(t * SR)), max(0, int(t * SR)) + len(x[: max(0, N - max(0, int(t * SR)))])), dst[max(0, int(t * SR)):max(0, int(t * SR)) + len(x[: max(0, N - max(0, int(t * SR)))])] + x[: max(0, N - max(0, int(t * SR)))])
    voz = ler(P / 'voz/voz.wav', af='highpass=f=75,equalizer=f=240:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=2.5,equalizer=f=9000:t=h:w=4000:g=1.5,acompressor=threshold=-21dB:ratio=3:attack=6:release=110:makeup=1')[:N]
    voz = np.vstack([voz, np.zeros((N - len(voz), 2), 'float32')]); rv = rms(voz, .02); voz *= db(-17) / rv; rv = db(-17)
    fala = np.zeros(N, 'float32')
    for f in T['falas']: fala[int(max(0, f['ini'] - .12) * SR):int((f['fim'] + .30) * SR)] = 1
    # música: uma só, do começo ao fim, abaixando pouco e devagar sob a voz
    # "casa": [101.6, "f16"] = o segundo 101,6 da música cai no começo da fala f16; "nivela": 1 aproxima os trechos baixos dos altos (música que cresce)
    mu = C['musica']; de = max(0, mu['casa'][0] - momento(T, mu['casa'][1])) if 'casa' in mu else mu.get('de', 0); niv = 'highpass=f=45,dynaudnorm=f=400:g=25:m=14:p=0.5:r=0.10,' if mu.get('nivela') else ''
    m = ler(casa.achar_som(P, mu['arquivo']), de, D + .5, af=niv + 'highpass=f=55,equalizer=f=2600:t=q:w=1.2:g=-4,treble=g=-4:f=6500,acompressor=threshold=-22dB:ratio=2.2:attack=60:release=600')[:N]; print(f'música a partir de {de:.1f} s', end=' | '); m = np.vstack([m, np.zeros((N - len(m), 2), 'float32')])
    m *= rv * db(mu['db']) / rms(m); alvo = np.where(fala > 0, db(mu.get('abaixa', -4)), 1).astype('float32')
    for z in mu.get('zonas', []): alvo[int(momento(T, z['de']) * SR):int(momento(T, z['ate']) * SR)] *= db(z['db'])
    m *= liso(alvo, .18, .45)[:, None]; m = borda(m, mu.get('entra', .04), mu.get('sai', .5))
    # som real de cada clipe
    nat = np.zeros((N, 2), 'float32'); cn = C.get('nativo', {'db': -13})
    for p in M['planos']:
        s = p.get('som', {})
        if not (p.get('clipe') or s.get('clipe')) or s.get('mudo') or cn.get('mudo'): continue      # imagem parada pode pegar o ambiente de um clipe: "som": {"clipe": "b-teste", "de": 11.2}
        cedo, cauda = min(s.get('cedo', .05), p['q0'] / FPS), s.get('cauda', .10); d = (p['q1'] - p['q0']) / FPS; de = s.get('de', p.get('de', 0)); arq = P / 'clipes' / f"{s.get('clipe') or p['clipe']}.mp4"
        x = ler(arq, de - cedo if de >= cedo else 0, d * p.get('vel', 1) + cedo + cauda, 'highpass=f=70' + (f",atempo={p['vel']}" if p.get('vel', 1) != 1 else ''))
        if not len(x): continue
        g = min(rv * db(cn['db'] + s.get('db', 0)) / rms(x, .0005), db(s.get('max', 26))); x = np.tanh(x * g / .5) * .5; poe(nat, borda(x, .02 if cedo else .004, .07), p['q0'] / FPS - cedo)
    nat *= liso(np.where(fala > 0, db(cn.get('abaixa', -4)), 1).astype('float32'), .03, .20)[:, None]      # a voz sempre passa por cima
    # efeitos escolhidos
    fx = np.zeros((N, 2), 'float32')
    for e in C.get('efeitos', []):
        arq = casa.achar_som(P, e['arq'])
        x = ler(arq, e.get('ini', 0), e.get('dur'), e.get('af', 'highpass=f=45')); pico = np.abs(x).max() + 1e-9; x = x / pico * rv * db(e.get('db', -4)) * 2.2
        poe(fx, borda(x, e.get('ent', .004), e.get('sai', .12)), momento(T, e['em']) if not isinstance(e['em'], (int, float)) else e['em'])
    mix = voz + m + nat + fx; tmp = P / 'saida/_som.wav'; (P / 'saida').mkdir(exist_ok=True)
    grava = lambda x, a, af=None: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-'] + (['-af', af] if af else []) + ['-ar', str(SR), '-c:a', 'pcm_s24le', str(a)], input=x.astype('float32').tobytes(), check=True)
    grava(mix, tmp); med = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(tmp), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float([l for l in med.splitlines() if 'I:' in l][-1].split()[1])
    grava(mix * db(-14 - I + .3), P / 'saida/som.wav', 'alimiter=limit=0.82:attack=3:release=60:level=disabled'); tmp.unlink()
    for n, x in (('voz', voz), ('musica', m), ('nativo', nat), ('efeitos', fx)):
        if n != 'voz': print(f'{n}: {20 * np.log10(rms(x) / rv):.0f} dB em relação à voz', end=' | ')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(P / 'saida/som.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.splitlines(); print('final', [l.strip() for l in r if 'I:' in l][-1], [l.strip() for l in r if 'Peak:' in l][-1])


if __name__ == '__main__': main()
