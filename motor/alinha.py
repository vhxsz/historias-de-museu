"""Tempo de cada palavra quando a voz vem sem ele (conector do ElevenLabs): o Whisper local ouve, casa o que ouviu com o texto do roteiro e o começo de cada palavra é acertado no som.

uso:  $M alinha.py <pasta> <audio>      grava voz/leitura.wav e .json e ajusta a duração, como o voz_eleven.py
      $M alinha.py <pasta> --teste      compara com o tempo oficial de uma leitura já gravada pela chave (não muda nada)
"""
import difflib, json, pathlib, re, subprocess, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import voz_eleven as ve
import casa; LG = casa.idioma(sys.argv[1]) if len(sys.argv) > 1 else 'pt'; SR = 48000
NUM = {'1': 'um', '2': 'dois', '3': 'tres', '6': 'seis', '60': 'sessenta', '70': 'setenta', '40': 'quarenta', '51': 'cinquenta e um', '90': 'noventa', '200': 'duzentos', '8': 'oito'}
ATRASO = [.04, .04, .04, .06, .12, .14, .20, .28]      # medido em 1.228 palavras em português com tempo oficial (eps. 8 a 14)


def ouvir(wav):
    """palavras que o Whisper ouviu: [(letras, começo, fim)] em segundos"""
    with tempfile.TemporaryDirectory() as d:
        w = pathlib.Path(d) / 'a.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-ar', '16000', '-ac', '1', str(w)], check=True)
        subprocess.run(['whisper-cli', '-m', casa.modelo(), '-l', LG, '-np', '-nfa', '-dtw', 'small', '-ojf', '-of', str(w.with_suffix('')), '-f', str(w)], check=True, capture_output=True); J = json.loads(w.with_suffix('.json').read_text(errors='replace'))
    L = []
    for s in J['transcription']:
        for t in s['tokens']:
            x = t['text']
            if x.startswith('[_') or not x.strip(): continue
            k = t['t_dtw'] / 100
            n = len(ve.puro(x))
            if x.startswith(' ') or not L: L.append([x.strip(), k - ATRASO[min(n, 7)], k + .08])
            else:
                if not ve.puro(L[-1][0]): L[-1][1] = k - ATRASO[min(n, 7)]
                L[-1][0] += x; L[-1][2] = k + .08 if n else L[-1][2]
    R = []
    for x, a, b in L:
        ps = NUM.get(re.sub(r'\D', '', x), x).split() if re.sub(r'\W', '', x).isdigit() else [x]
        for i, p in enumerate(ps):
            if ve.puro(p): R.append((ve.puro(p), a + (b - a) * i / len(ps), a + (b - a) * (i + 1) / len(ps)))
    return R


def energia(wav):
    """volume em dB a cada 5 ms"""
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(wav), '-ar', '16000', '-ac', '1', '-f', 's16le', '-'], check=True, capture_output=True).stdout, 'int16') / 32768; n = 80; m = len(y) // n; return 10 * np.log10((y[:m * n].reshape(m, n) ** 2).mean(1) + 1e-9), m * .005


def alinhar(wav, alvo):
    """alvo = palavras do roteiro, na ordem; devolve [(começo, fim)]"""
    O = ouvir(wav); a, b = [ve.puro(p) for p in alvo], [o[0] for o in O]; E, dur = energia(wav); T = [None] * len(a)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i1 - i0 == j1 - j0):
            for i, j in zip(range(i0, i1), range(j0, j1)): T[i] = [O[j][1], O[j][2]]
        elif tag == 'replace':          # número diferente de palavras: reparte o trecho pelo tamanho delas
            x, y = O[j0][1], O[j1 - 1][2]; c = np.cumsum([0] + [len(p) + 1 for p in a[i0:i1]]); c = x + (y - x) * c / c[-1]
            for i in range(i0, i1): T[i] = [c[i - i0], c[i - i0 + 1]]
    faltou = sum(t is None for t in T); i = 0
    while i < len(T):
        if T[i] is None:
            j = i
            while j < len(T) and T[j] is None: j += 1
            x = T[i - 1][1] if i else 0; y = T[j][0] if j < len(T) else dur; y = max(y, x + .08 * (j - i))
            for k in range(i, j): T[k] = [x + (y - x) * (k - i) / (j - i), x + (y - x) * (k - i + 1) / (j - i)]
            i = j
        i += 1
    # silêncios de verdade: a palavra depois de um silêncio começa onde o som volta, e a de antes acaba onde ele some
    q = E < max(-46, np.percentile(E, 95) - 34); S = []; i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j]: j += 1
        if j - i >= 24: S.append((i * .005, j * .005))
        i = max(j, i + 1)
    for s0, s1 in S:
        if s0 < .02 or s1 > dur - .02: continue
        k = min(range(1, len(T)), key=lambda i: abs(T[i][0] - s1) + .6 * abs(T[i - 1][1] - s0) + (0 if re.search(r'[.,:;!?…]$', alvo[i - 1]) else .12))
        if abs(T[k][0] - s1) < .45: T[k][0] = s1; T[k - 1][1] = min(T[k - 1][1], s0) if T[k - 1][0] < s0 - .05 else s0
    for i in range(len(T)):
        if i: T[i][0] = max(T[i][0], T[i - 1][0] + .06)
        lim = T[i + 1][0] if i + 1 < len(T) else dur; T[i][1] = min(max(T[i][1], T[i][0] + .06), max(lim, T[i][0] + .06))
    return T, faltou, difflib.SequenceMatcher(None, a, b, False).ratio()


if __name__ == '__main__':
    P = pathlib.Path(sys.argv[1]).resolve(); alvo = [p for f in json.loads((P / 'roteiro.json').read_text())['falas'] for p in f['fala'].split()]
    if sys.argv[2] == '--teste':
        T, f, r = alinhar(P / 'voz/leitura.wav', alvo); C = json.loads((P / 'voz/leitura.json').read_text()); e = np.array([t[0] - c['t'] for t, c in zip(T, C)]); print(f'{P.name}: igual {r:.0%}, sem par {f}; erro no começo: meio {np.median(e)*1000:+.0f} ms, metade dentro de {np.median(abs(e))*1000:.0f} ms, 90% dentro de {np.percentile(abs(e), 90)*1000:.0f} ms, pior {abs(e).max()*1000:.0f} ms em "{alvo[int(abs(e).argmax())]}"'); ini = [i for i in range(len(alvo)) if i == 0 or re.search(r'[.:!?…,]$', alvo[i - 1])]; print(f'   depois de pontuação: 90% dentro de {np.percentile(abs(e[ini]), 90)*1000:.0f} ms, pior {abs(e[ini]).max()*1000:.0f} ms')
    else:
        s = P / 'voz/leitura.wav'; s.parent.mkdir(exist_ok=True); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[2], '-af', 'highpass=f=60', '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_s16le', str(s)], check=True); T, f, r = alinhar(s, alvo)
        s.with_suffix('.json').write_text(json.dumps([{'p': p, 't': round(a, 3), 'd': round(max(.04, b - a), 3)} for p, (a, b) in zip(alvo, T)], ensure_ascii=False)); print(f'texto ouvido igual {r:.0%}, {f} palavras sem par, {T[-1][1]:.1f} s, {len(T) / T[-1][1] * 60:.0f} por minuto'); ve.ajustar(P, s)
