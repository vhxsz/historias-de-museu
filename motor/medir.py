#!/usr/bin/env python3
"""Mede os posts do próprio canal: qual é o normal, o que passou dele e quanto as pessoas assistem.

Uso: $M medir.py <resposta-do-buffer.json> [--desde 2026-12-01] [--horas 20] [--todos]

A resposta vem do conector do Buffer: list_posts com status ["sent"], first 100 e includeMetrics true.
O app salva a resposta grande num arquivo; passe esse arquivo aqui.

Método (vídeo do canal AdFen, 20/12/2026):
- normal = mediana dos vídeos do próprio canal, nunca a de canal grande;
- acerto = 3 vezes o normal ou mais;
- acertou: os próximos cinco repetem o formato com uma ideia nova;
- 20 a 30 vídeos sem acerto: troca a ideia, não o horário.
"""
import datetime as d
import json
import pathlib
import re
import statistics as st
import sys

AQUI = pathlib.Path(__file__).resolve().parent
BR = d.timezone(d.timedelta(hours=-3))


def opcao(nome, padrao):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


def nomes():
    """Junta o registro das historinhas com o da série de cinema: número do post -> nome do vídeo."""
    N = {}
    a = AQUI.parent.parent / 'historias' / 'agendados.json'
    if a.exists():
        for x in json.loads(a.read_text()):
            if x.get('post'):
                N[x['post']] = x['video']
    for p in AQUI.parent.glob('*/postado.json'):
        for x in json.loads(p.read_text())['posts']:
            N[x['post']] = f"cinema-{p.parent.name}/{x['ep']}"
    return N


def tipo(video):
    if video.startswith('cinema-'):
        return 'cinema'
    if video.startswith('serie-'):
        return 'história em série'
    return 'curiosidade ou avulso'


def main():
    J = json.loads(pathlib.Path(sys.argv[1]).read_text())
    J = json.loads(J[0]['text']) if isinstance(J, list) else J
    desde, horas, todos, N = opcao('--desde', '2026-12-01'), float(opcao('--horas', 20)), '--todos' in sys.argv, nomes()
    agora, V = d.datetime.now(d.timezone.utc), []
    for e in J['edges']:
        n = e['node']
        dur = next((a['video']['durationMs'] / 1000 for a in n['assets'] if a.get('video')), None)
        q = d.datetime.fromisoformat((n.get('sentAt') or n['dueAt']).replace('Z', '+00:00'))
        m = {k['type']: k['value'] for k in (n.get('metrics') or [])}
        if not dur or q.strftime('%Y-%m-%d') < desde or m.get('views') is None or (agora - q).total_seconds() < horas * 3600:
            continue
        nome = N.get(n['id'], '')
        V.append({'rede': n['channelService'], 'q': q.astimezone(BR), 'v': m['views'], 't': m.get('averageTimeWatched') or None,
                  'dur': dur, 'com': m.get('comments') or 0, 'nome': nome or re.sub(r'\s+', ' ', n['text'])[:40], 'tipo': tipo(nome)})
    for rede in sorted({x['rede'] for x in V}):
        X = sorted((x for x in V if x['rede'] == rede), key=lambda x: -x['v'])
        normal = st.median(x['v'] for x in X)
        T = [x for x in X if x['t']]
        print(f"\n== {rede}: {len(X)} vídeos com mais de {horas:.0f} h | normal {normal:.0f} views | maior {X[0]['v']} | comentários {sum(x['com'] for x in X)}"
              + (f" | assistem {st.median(x['t'] for x in T):.0f} s ({100 * st.median(x['t'] / x['dur'] for x in T):.0f}%)" if T else ''))
        for t in sorted({x['tipo'] for x in X}):
            G = [x for x in X if x['tipo'] == t]
            print(f"   {t}: {len(G)} vídeos, mediana {st.median(x['v'] for x in G):.0f}, de {G[-1]['v']} a {G[0]['v']}")
        A = [x for x in X if x['v'] >= 3 * normal]
        print(f"   acertos (3x o normal ou mais): {len(A)} de {len(X)}")
        for x in (X if todos else A[:8] or X[:3]):
            print(f"   {x['v']:>7} {x['v'] / max(normal, 1):5.1f}x  {x['q']:%d/%m %Hh}  " + (f"{x['t']:.0f} s de {x['dur']:.0f}  " if x['t'] else '') + x['nome'])


if __name__ == '__main__':
    main()
