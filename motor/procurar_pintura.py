"""Procura pinturas e gravuras de uso livre no Wikimedia Commons (só lê textos: gasta poucos KB).
uso: $M procurar_pintura.py assunto "coffee house 17th century"      mostra as categorias que existem
     $M procurar_pintura.py categoria "Coffee drinking in art" ...   mostra as imagens com 1000 px ou mais, em domínio público ou CC0
     $M procurar_pintura.py folha vitrine.jpg "cat:Carl Spitzweg" "Spitzweg Scharwache" ...   busca por texto (ou categoria, com cat:, começo do nome do arquivo, com ini:, ou o nome inteiro, com arq:, que funcionam mesmo com a busca deles congestionada) e monta uma folha numerada para escolher olhando: uns 25 KB por imagem"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request


def pede(**k):
    """uma consulta; insiste quando o servidor está ocupado e junta as continuações (os dados das imagens vêm em pedaços)"""
    tudo, mais, erro = {}, {}, ''
    for _ in range(14):
        u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', **k, **mais})
        try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'image-search-script/1.0'}), timeout=25))
        except urllib.error.HTTPError as e: erro = f'erro {e.code}'; time.sleep(min(int(e.headers.get('Retry-After') or 3), 8)); continue
        except OSError as e: erro = str(e)[:80]; time.sleep(2); continue
        if d.get('error'): erro = d['error'].get('code', '?'); time.sleep(2.5); continue
        q = d.get('query', {})
        for c, v in q.items():
            if isinstance(v, dict): [tudo.setdefault(c, {}).setdefault(n, {}).update(p) if isinstance(p, dict) else None for n, p in v.items()]
            elif isinstance(v, list): tudo.setdefault(c, []).extend(v)
        if k.get('prop') and d.get('continue') and any('imageinfo' not in p for p in tudo.get('pages', {}).values()): mais = d['continue']; continue
        return {'query': tudo}
    print(f'   (sem resposta do Wikimedia: {erro})', flush=True); return {'query': tudo}


def assunto(t): print(t, '→', [x['title'][9:] for x in pede(list='search', srsearch=t, srnamespace=14, srlimit=10, srprop='').get('query', {}).get('search', [])], flush=True)


def categoria(c):
    d = pede(generator='categorymembers', gcmtitle='Category:' + c, gcmtype='file', gcmlimit=60, prop='imageinfo', iiprop='size|extmetadata', iiextmetadatafilter='LicenseShortName|Artist'); boas = []
    for p in d.get('query', {}).get('pages', {}).values():
        i = p.get('imageinfo', [{}])[0]; m = i.get('extmetadata', {}); f = lambda k: re.sub('<[^>]+>', '', m.get(k, {}).get('value', ''))[:30].strip()
        if min(i.get('width', 0), i.get('height', 0)) >= 1000 and re.search('public|cc0|no restr', f('LicenseShortName'), re.I): boas.append((i['size'], f"   {i['width']}x{i['height']} {i['size'] / 1e6:.1f} MB | {f('LicenseShortName')} | {f('Artist')} | {p['title'][5:]}"))
    subs = pede(list='categorymembers', cmtitle='Category:' + c, cmtype='subcat', cmlimit=40).get('query', {}).get('categorymembers', [])
    print(f'## {c}: {len(boas)} boas', *[x for _, x in sorted(boas)[:20]], '   dentro dela: ' + ', '.join(x['title'][9:] for x in subs)[:600], sep='\n', flush=True)


def folha(saida, termos, por=24):
    arq = [q[4:] for q in termos if q.startswith('arq:')]; termos = [q for q in termos if not q.startswith('arq:')] + (['arq:' + '|'.join('File:' + x for x in arq[i:i + 40]) for i in range(0, len(arq), 40)])
    import io; from concurrent.futures import ThreadPoolExecutor; from PIL import Image, ImageDraw
    L, vistos = [], set()
    for q in termos:
        g = dict(generator='categorymembers', gcmtitle='Category:' + q[4:], gcmtype='file', gcmlimit=60) if q.startswith('cat:') else dict(generator='allimages', gaiprefix=q[4:], gailimit=60) if q.startswith('ini:') else dict(titles=q[4:]) if q.startswith('arq:') else dict(generator='search', gsrsearch=q + ' filetype:bitmap', gsrnamespace=6, gsrlimit=50)
        n = 0
        for p in sorted(pede(**g, prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=330, iiextmetadatafilter='LicenseShortName|Artist').get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
            i = p.get('imageinfo', [{}])[0]; m = i.get('extmetadata', {}); f = lambda k: re.sub('<[^>]+>', '', m.get(k, {}).get('value', '')).strip()[:26]
            if (n < por or q.startswith('arq:')) and p['title'] not in vistos and min(i.get('width', 0), i.get('height', 0)) >= 700 and re.search('public|cc0|no restr', f('LicenseShortName'), re.I): n += 1; vistos.add(p['title']); L.append((i['thumburl'], f"{i['width']}x{i['height']} | {f('LicenseShortName')} | {f('Artist')} | {p['title'][5:]}"))
        print(f'{q[:60]}: {n}', flush=True)

    def pega(u):
        for _ in range(4):
            try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'image-search-script/1.0'}), timeout=25).read())).convert('RGB')
            except urllib.error.HTTPError as e: time.sleep(int(e.headers.get('Retry-After') or 2))
            except OSError: time.sleep(1)
    with ThreadPoolExecutor(4) as x: I = list(x.map(pega, [u for u, _ in L]))
    if not L: return print('nada livre com esses nomes')
    c, w, h = 8, 240, 290; T = Image.new('RGB', (c * w, -(-len(L) // c) * h), (18, 18, 18)); d = ImageDraw.Draw(T)
    for k, im in enumerate(I):
        x, y = k % c * w, k // c * h
        if im: im.thumbnail((w - 6, h - 6)); T.paste(im, (x + 3, y + 3))
        d.rectangle((x + 3, y + 3, x + 37, y + 23), fill=(0, 0, 0)); d.text((x + 8, y + 7), str(k + 1), fill=(255, 215, 90))
    T.save(saida, quality=82); print(*[f'{k + 1:3} {t}' for k, (_, t) in enumerate(L)], sep='\n')


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('assunto', 'categoria', 'folha'): sys.exit(__doc__)
    if sys.argv[1] == 'folha': sys.exit(folha(sys.argv[2], sys.argv[3:]))
    for t in sys.argv[2:]: {'assunto': assunto, 'categoria': categoria}[sys.argv[1]](t); time.sleep(1.2)
