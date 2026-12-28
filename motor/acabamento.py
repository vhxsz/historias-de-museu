"""Capa e créditos de um episódio de pinturas.
uso: $M acabamento.py <pasta> <video.mp4>     grava saida/capa.jpg (primeiro quadro) e creditos.md (de pinturas.json)"""
import json, pathlib, subprocess, sys, urllib.parse
P = pathlib.Path(sys.argv[1]).resolve(); V = P / 'saida' / sys.argv[2]; d = json.loads((P / 'pinturas.json').read_text())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(V), '-frames:v', '1', '-q:v', '2', str(P / 'saida/capa.jpg')], check=True)
L = ['# Pinturas usadas', '', 'Todas pela página de cada uma no Wikimedia Commons. Salvo indicação, em domínio público.', '']
for i in d['itens']:
    if i['id'] not in d.get('credita', [i['id']]): continue
    L.append(f"- {i['obra']}, {i['autor']}. {i.get('acervo', 'Acervo não informado')}. {i.get('licenca', 'Domínio público')}. https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(i['commons'].replace(' ', '_'))}")
(P / 'creditos.md').write_text('\n'.join(L) + '\n'); print(P.name, 'capa.jpg e creditos.md,', len(L) - 4, 'pinturas')
