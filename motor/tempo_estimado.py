"""Tempo provisório da narração: serve só para montar e conferir as cenas enquanto a voz não é gravada.
uso: $M tempo_estimado.py <pasta>     escreve voz/tempo.json com "estimado": 1. O voz_eleven.py --gravar substitui por cima.
Com tempo provisório, o som.py e o exportar.py se recusam a rodar: vídeo sem voz não sai daqui."""
import json, pathlib, re, sys, unicodedata
P = pathlib.Path(sys.argv[1]).resolve(); R = json.loads((P / 'roteiro.json').read_text()); t = R['inicio']; F = []; esc = 1.0
def sil(p): q = unicodedata.normalize('NFD', p.lower()); return max(1, len(re.findall(r'[aeiou]+', ''.join(c for c in q if unicodedata.category(c) != 'Mn'))))
for f in R['falas']:
    ini = t; t += .06; W = []
    for p in f['fala'].split(): d = (.055 + .108 * sil(p)) * esc; W.append(dict(p=p, t=round(t, 3), d=round(d, 3))); t += d + .035 + (.24 if p[-1] == '…' else .20 if p[-1] in '!?.' else .13 if p[-1] in ':,' else 0) * (p != f['fala'].split()[-1])
    F.append(dict(id=f['id'], fala=f['fala'], ini=round(ini, 3), fim=round(t, 3), palavras=W)); t += f['pausa']
(P / 'voz').mkdir(exist_ok=True); q = P / 'voz/tempo.json'
if q.exists() and not json.loads(q.read_text()).get('estimado'): sys.exit('PAREI: esta pasta já tem a voz de verdade')
q.write_text(json.dumps(dict(duracao=round(t + R['cauda'], 3), estimado=1, falas=F), ensure_ascii=False, indent=0)); print('duração estimada', round(t + R['cauda'], 1))
