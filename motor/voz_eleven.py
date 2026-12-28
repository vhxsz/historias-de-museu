"""Voz do ElevenLabs no motor de cinema: lê o episódio inteiro de uma vez, com a emoção marcada trecho por trecho, e já traz o tempo de cada palavra.

uso:  $M voz_eleven.py <pasta>                    mostra o texto e o custo. Não gasta nada
      $M voz_eleven.py <pasta> --gravar           grava e ajusta a duração. A resposta fica em voz/eleven/: rodar de novo não gasta
      $M voz_eleven.py <pasta> --gravar --outra   pede outra leitura do mesmo texto (gasta de novo)
      $M voz_eleven.py <pasta> --simular x.json   usa uma resposta já guardada, para testar
No roteiro.json, cada fala pode ter "ler": o texto falado com as marcações, "[laughing] É sério! Três bules por dia." (mesmas palavras da legenda). Sem "ler", usa a "fala".
Marcação: em inglês, uma emoção por trecho, só onde ela muda. Pausa se faz com pontuação ("…"), não com SSML.
A chave vem da variável ELEVENLABS_API_KEY e nunca fica escrita em arquivo. Gasta crédito: só com --gravar.
"""
import argparse, base64, hashlib, json, pathlib, re, subprocess, sys, unicodedata
import numpy as np
sys.dont_write_bytecode = True; AQUI = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI)); import voz as passo

MODELO, SR = 'eleven_v4', 48000
limpo = lambda s: re.sub(r'\[[^\]]*\]', ' ', s).split(); puro = lambda s: re.sub(r'\W', '', unicodedata.normalize('NFD', s)).lower()   # sem acento: "ler" pode ter "sêde" para o som certo e a legenda, "sede"


def texto(R):
    """uma linha por grupo de falas; a emoção vale até o fim da linha ou até a próxima marcação"""
    de = {i: k for k, g in enumerate(R.get('grupos', [])) for i in g}; L, ant = [], None
    for f in R['falas']:
        t = f.get('ler', f['fala']); a, b = [puro(x) for x in limpo(t)], [puro(x) for x in f['fala'].split()]
        if a != b: raise SystemExit(f"{f['id']}: o texto falado e a legenda têm palavras diferentes\n  {a}\n  {b}")
        k = de.get(f['id'], 'solta')
        if L and k == ant and (k != 'solta' or len(limpo(L[-1] + t)) <= 26): L[-1] += ' ' + t
        else: L.append(t)
        ant = k
    return '\n'.join(L)


def palavras(r):
    """junta as letras em palavras, pulando o que está entre colchetes"""
    al = r['alignment']; W, cur, dentro = [], None, False
    for c, a, b in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
        if c == '[': dentro = True
        if dentro or c.isspace():
            if cur: W.append(cur); cur = None
            if c == ']': dentro = False
            continue
        cur = [cur[0] + c, cur[1], b] if cur else [c, a, b]
    return W + ([cur] if cur else [])


def pedir(R, tx, d, outra):
    v = R.get('eleven', {}); voz = v.get('voz_id') or sys.exit('PAREI: ponha "eleven": {"voz_id": "..."} no roteiro.json'); h = hashlib.sha1(json.dumps([voz, MODELO, tx, v.get('estabilidade', .4)]).encode()).hexdigest()[:12]; d.mkdir(parents=True, exist_ok=True); L = sorted(d.glob(f'{h}-*.json'))
    if L and not outra: print('leitura já guardada: não gastou nada'); return L[-1]
    import os, urllib.request; k = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('PAREI: falta ELEVENLABS_API_KEY no ambiente. Sem chave, use o conector do ElevenLabs e o alinha.py.')
    r = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voz}/with-timestamps?output_format=mp3_44100_128', json.dumps({'text': tx, 'model_id': MODELO, 'language_code': R.get('idioma', 'pt'), 'voice_settings': {'stability': v.get('estabilidade', .4)}}).encode(), {'xi-api-key': k, 'Content-Type': 'application/json'}), timeout=300).read())
    j = d / f'{h}-{len(L)}.json'; j.write_text(json.dumps(r)); print('gravado:', j.name); return j


def usar(P, j):
    """resposta guardada -> voz/leitura.wav e .json, e o roteiro passa a usar essa leitura"""
    r = json.loads(j.read_text()); R = json.loads((P / 'roteiro.json').read_text()); W = palavras(r); alvo = [p for f in R['falas'] for p in f['fala'].split()]
    if [puro(w[0]) for w in W] != [puro(p) for p in alvo]: raise SystemExit('a leitura guardada é de outro texto')
    s = P / 'voz/leitura.wav'; s.parent.mkdir(exist_ok=True); m = s.with_suffix('.mp3'); m.write_bytes(base64.b64decode(r['audio_base64']))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(m), '-af', 'highpass=f=60', '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_s16le', str(s)], check=True); m.unlink()
    s.with_suffix('.json').write_text(json.dumps([{'p': p, 't': round(a, 3), 'd': round(max(.04, b - a), 3)} for p, (_, a, b) in zip(alvo, W)], ensure_ascii=False)); print(f'leitura: {W[-1][2]:.1f} s, {len(W)} palavras, {len(W) / W[-1][2] * 60:.0f} por minuto')
    return s


def ajustar(P, s, lo=60.6, hi=64):
    """deixa o vídeo entre 1min00,6 e 1min04: primeiro encurta ou alonga o silêncio de dentro das falas, depois mexe no ritmo (até 12%, sem mudar o tom) ou dá um respiro entre elas"""
    arq = P / 'roteiro.json'; R = json.loads(arq.read_text()); hi = min(hi, max(lo + .9, sum(len(f['fala'].split()) for f in R['falas']) / 2.53))          # nunca abaixo de 150 palavras por minuto
    R['voz'] = {'arquivo': str(s.relative_to(P)), 'ritmo': 1.0, 'aperta': .3, 'folga': 0, 'piso': 4}
    def dur(): arq.write_text(json.dumps(R, ensure_ascii=False, indent=1)); passo.main(str(P)); return json.loads((P / 'voz/tempo.json').read_text())['duracao']
    d = dur()
    for a in ((.4, .55, .75) if d < lo else (.22, .16) if d > hi else ()):
        if lo <= d <= hi: break
        R['voz']['aperta'] = a; d = dur()
    if d < lo: R['voz']['folga'] = round((lo + .1 - d) / max(1, len(R['falas']) - 2), 3); d = dur()
    if d > hi: R['voz']['ritmo'] = round(min(1.12, d / (hi - .3)), 3); d = dur()
    print(f"duração {d:.1f} s com silêncio {R['voz']['aperta']}, respiro {R['voz']['folga']} e ritmo {R['voz']['ritmo']}"); return d


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('pasta'); A.add_argument('--gravar', action='store_true'); A.add_argument('--outra', action='store_true'); A.add_argument('--simular'); x = A.parse_args(); P = pathlib.Path(x.pasta).resolve(); R = json.loads((P / 'roteiro.json').read_text()); tx = texto(R)
    if x.simular: ajustar(P, usar(P, pathlib.Path(x.simular)))
    elif x.gravar: ajustar(P, usar(P, pedir(R, tx, P / 'voz/eleven', x.outra)))
    else: print(tx); print(f"\n{len(limpo(tx))} palavras, até {len(tx)} créditos. Para gravar: --gravar")
