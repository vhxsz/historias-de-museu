"""Quadros de museu em domínio público como cenas do vídeo: sem IA de imagem, sem crédito, sem assinatura.

uso:  $M pintura.py <pasta>        lê <pasta>/pinturas.json, baixa o que falta (Wikimedia Commons, 0,5 a 3 MB cada) para pinturas/, prepara quadros/<id>.png e grava creditos.md
"credita": ["vaso", "madeira"] em pinturas.json põe nos créditos o quadro que só entrou como pedaço de peça montada à mão (pecas.py)
Cada item: {"id": "aponta", "commons": "nome do arquivo.jpg", "largura": 1920, "autor": "...", "obra": "...", "acervo": "..."}
  "largura": 0 baixa o original. O Commons só entrega 1280, 1920 e 3840 prontos.
  "limpa": 1           pinta os cantos brancos de um quadro oval com as cores de dentro
  "estende": 0.3       cresce a tela 30% para baixo (reflexo borrado que escurece): o rosto sobe e a legenda cai na roupa, não na boca
  "contraste": 1.6     mapa e gravura apagados ganham traço
  "luz": 0.7           escurece (menos de 1) ou clareia
  "cola": {"de": "muda", "x": .5, "y": .55, "alto": .6, "papel": 1}      recorta outra pintura (de fundo de papel claro) e põe por cima, com sombra; a máscara da frente sai pronta
"pecas" (no mesmo arquivo): recortes para o teatro de papel, gravados em quadros/pecas/<id>.png
  {"id": "palheta", "de": "oficial", "como": "gente"}      gente ou bicho, pelo recorte do macOS · "papel": desenho em papel claro · "escuro": objeto claro em fundo escuro · "forma": o próprio "poligono", traçado à mão na pintura original
  "corte": [x0, y0, x1, y1] e "poligono": [[x, y], ...] em fração da pintura limitam a área · "alto": altura final em pontos · "mantem": 1 não apara as sobras (para duas peças ficarem no mesmo lugar)
Só entra o que a página do Commons marca como domínio público ou CC0: confira antes de pôr na lista.
"""
import json, pathlib, sys, time, urllib.error, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); Image.MAX_IMAGE_PIXELS = 200_000_000


def baixar(P, x):
    a = P / f"pinturas/{x['id']}.jpg"; a.parent.mkdir(parents=True, exist_ok=True)
    if a.exists(): return a
    u = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(x['commons']) + (f"?width={x['largura']}" if x.get('largura') else '')
    for v in range(4):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'image-fetch/1.0'}), timeout=60).read(); break
        except urllib.error.HTTPError as e: time.sleep(3 + int(e.headers.get('Retry-After') or 2))
    else: raise SystemExit(f"não baixou {x['commons']}")
    a.write_bytes(b); print(f"{x['id']}: {len(b) / 1e6:.1f} MB"); return a


def limpar(im):
    """cantos brancos (moldura oval sobre papel): vira a cor de dentro, com borda macia"""
    import viva
    q = im.convert('RGB').resize((im.width // 4, im.height // 4)); m = Image.new('L', (q.width + 2, q.height + 2), 255); g = q.convert('L').point(lambda v: 255 if v > 200 else 0); m.paste(g, (1, 1))
    for c in ((0, 0), (q.width + 1, 0), (0, q.height + 1), (q.width + 1, q.height + 1)): ImageDraw.floodfill(m, c, 128)
    m = m.point(lambda v: 255 if v == 128 else 0).crop((1, 1, q.width + 1, q.height + 1)).filter(ImageFilter.MaxFilter(9)); r = viva.tampar(q, m).permute(1, 2, 0).numpy(); f = Image.fromarray((np.clip(r, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(14)).resize(im.size, Image.BICUBIC)
    return Image.composite(f, im, m.filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BICUBIC))


def estender(im, f):
    """tela maior para baixo: o fim do quadro se reflete, borra e escurece até quase preto"""
    a = np.asarray(im.convert('RGB'), 'float32'); h = a.shape[0]; n = int(h * f); r = np.concatenate([a, a[h - 1:h - 1 - n:-1]]); o = Image.fromarray(r.astype('uint8')); t = np.clip((np.arange(h + n) - h * .93) / (h * .07 + n * .55), 0, 1)[:, None, None]
    b = np.asarray(o.filter(ImageFilter.GaussianBlur(h * .045)), "float32"); k = np.clip(t * 4.5, 0, 1); r = (r * (1 - k) + b * k) * (1 - .82 * t); return Image.fromarray(r.clip(0, 255).astype('uint8'))


def recortar(im, corta=1.0):
    """tira o papel claro de uma prancha de botânica: fica só o desenho"""
    a = np.asarray(im.convert('RGB'), 'float32') / 255; papel = np.median(a[a.shape[0] // 4:a.shape[0] // 2, a.shape[1] // 6:a.shape[1] // 4].reshape(-1, 3), 0); d = np.sqrt(((a - papel) ** 2).sum(2)); verde = a[..., 1] - a[..., 2] - (papel[1] - papel[2]); verm = a[..., 0] - a[..., 1] - (papel[0] - papel[1])
    s = np.clip((np.maximum(d * .8, np.maximum(verde * 2.2, verm * 2)) - .13) / .12, 0, 1); m = Image.fromarray((s * 255).astype('uint8')).filter(ImageFilter.MedianFilter(5)); from scipy import ndimage as nd
    b = np.asarray(m.filter(ImageFilter.MaxFilter(7))) > 90; L, n = nd.label(b); t = nd.sum(b, L, range(1, n + 1)); k = int(np.argmax([v if np.abs(np.array(nd.center_of_mass(L == i + 1)) / b.shape - .5).max() < .3 else 0 for i, v in enumerate(t)])) + 1 if n < 60 else int(np.argmax(t)) + 1
    s = np.asarray(m, 'float32') * (L == k); q = s > 110; fur = nd.binary_fill_holes(q) & ~q; H, k = nd.label(fur); t = nd.sum(fur, H, range(1, k + 1)); s = np.where(np.isin(H, [i + 1 for i, v in enumerate(t) if v < 260]), 255., s);          # só furinho de nervura; vão entre folhas continua vão
    im = im.convert('RGBA'); im.putalpha(Image.fromarray(s.astype('uint8')).filter(ImageFilter.GaussianBlur(1.1))); im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 60 else 0).getbbox()); return im.crop((0, 0, im.width, int(im.height * corta)))


def parede(P, x):
    """quadros lado a lado na parede do museu: a foto de um quadro emoldurado empresta a moldura para as outras pinturas"""
    m = x['parede']; F = Image.open(P / f"quadros/{m['moldura']}.png").convert('RGB'); w, h = F.size; Q = [(a * w, b * h) for a, b in m['dentro']]; out = []
    for i in m['quadros']:
        if i == m['moldura']: out.append(F); continue
        im = Image.open(P / f'quadros/{i}.png').convert('RGB'); lw, lh = Q[1][0] - Q[0][0], Q[3][1] - Q[0][1]; r = lw / lh; c = min(im.width, im.height * r), min(im.height, im.width / r); x0, y0 = (im.width - c[0]) / 2, (im.height - c[1]) * .25; im = im.crop((int(x0), int(y0), int(x0 + c[0]), int(y0 + c[1])))
        A, B = [], []                      # perspectiva: do quadro emoldurado para a pintura reta
        for (X, Y), (u, v) in zip(Q, ((0, 0), (im.width, 0), (im.width, im.height), (0, im.height))): A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]; B += [u, v]
        t = im.transform((w, h), Image.PERSPECTIVE, np.linalg.solve(np.array(A), np.array(B)).tolist(), Image.BICUBIC); M = Image.new('L', (w, h), 0); ImageDraw.Draw(M).polygon(Q, fill=255); t = Image.fromarray((np.asarray(t, 'float32') * m.get('luz', .9)).clip(0, 255).astype('uint8')); s = Image.new('L', (w, h), 0); ImageDraw.Draw(s).polygon(Q, outline=255, width=26); s = s.filter(ImageFilter.GaussianBlur(14)); t = Image.composite(Image.new('RGB', (w, h), (8, 6, 5)), t, s.point(lambda v: int(v * .55))); out.append(Image.composite(t, F, M.filter(ImageFilter.GaussianBlur(1.2))))
    k = m.get('come', .012); out = [o.crop((int(k * w), 0, w, h)) for o in out]; w = out[0].width; o = Image.new('RGB', (w * len(out), h)); [o.paste(q, (i * w, 0)) for i, q in enumerate(out)]; a = np.asarray(o, 'float32').copy()
    for i in range(1, len(out)): c = i * w; e = a[:, c - 1] - a[:, c]; f = np.linspace(.5, 0, 50)[None, :, None]; from scipy import ndimage as nd; e = nd.gaussian_filter1d(e, 20, axis=0)[:, None]; a[:, c:c + 50] += e * f; a[:, c - 50:c] -= e * f[:, ::-1]
    Image.fromarray(a.clip(0, 255).astype('uint8')).save(P / f"quadros/{x['id']}.png", compress_level=1); print(x['id'], o.size)


def preparar(P, x, X):
    if x.get('parede'): return parede(P, x)
    o = P / f"quadros/{x['id']}.png"; o.parent.mkdir(exist_ok=True); fonte = P / f"pinturas/{x.get('base', x['id'])}.jpg"; im = Image.open(fonte).convert('RGB')
    if x.get('corte'): a, b, c, d = x['corte']; im = im.crop((int(a * im.width), int(b * im.height), int(c * im.width), int(d * im.height)))
    if x.get('vira'): im = im.rotate(x['vira'], expand=True)          # graus, sentido anti-horário
    if x.get('satura') is not None: from PIL import ImageEnhance; im = ImageEnhance.Color(im).enhance(x['satura'])
    k = x.get('alto', 2400) / im.height; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS) if k > 1 or k < .8 else im
    if x.get('limpa'): im = limpar(im)
    if x.get('estende'): im = estender(im, x['estende'])
    if x.get('contraste'): from PIL import ImageEnhance; im = ImageEnhance.Contrast(im).enhance(x['contraste'])
    if x.get('luz'): im = Image.fromarray((np.clip(np.asarray(im, 'float32') / 255 * x['luz'], 0, 1) * 255).astype('uint8'))
    if x.get('tom'): im = Image.fromarray((np.asarray(im, 'float32') * np.array(x['tom'], 'float32')).clip(0, 255).astype('uint8'))
    if x.get('cola'):
        c = x['cola']; f = recortar(Image.open(P / f"pinturas/{c['de']}.jpg"), c.get('corta', 1.0)); h = int(c['alto'] * im.height); f = f.resize((round(f.width * h / f.height), h), Image.LANCZOS); px, py = int(c['x'] * im.width - f.width / 2), int(c['y'] * im.height - h / 2); A = Image.new('L', im.size, 0); A.paste(f.getchannel('A'), (px, py))
        halo = Image.new('L', im.size, 0); ImageDraw.Draw(halo).ellipse((px - f.width * .35, py - h * .1, px + f.width * 1.35, py + h * 1.1), fill=int(255 * c.get('halo', .5))); im = Image.composite(Image.new('RGB', im.size, tuple(c.get('cor', (255, 214, 140)))), im, halo.filter(ImageFilter.GaussianBlur(h * .16)).point(lambda v: int(v * .55)))
        som = ImageChops.offset(A, 26, 34).filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .7)); im = Image.composite(Image.new('RGB', im.size, (12, 8, 4)), im, som); cam = Image.new('RGB', im.size); cam.paste(f.convert('RGB'), (px, py)); im = Image.composite(cam, im, A)
    im.save(o, compress_level=1)
    if x.get('cola'): time.sleep(.05); A.resize((1080, round(im.height * 1080 / im.width))).save(P / f"quadros/{x['id']}.frente.png")
    elif (P / f"quadros/{x['id']}.frente.png").exists(): (P / f"quadros/{x['id']}.frente.png").unlink()
    print(x['id'], im.size)


def no_escuro(im):
    """objeto iluminado em fundo escuro (natureza-morta): compara cada ponto com o escuro em volta"""
    from scipy import ndimage as nd
    a = np.asarray(im.convert('RGB'), 'float32') / 255; k = 4; g = nd.gaussian_filter(a.max(2), 1.5); q = g[::k, ::k]; f = nd.zoom(nd.gaussian_filter(nd.minimum_filter(nd.gaussian_filter(q, 4), 70), 30), k, order=1); f = np.pad(f, ((0, max(0, g.shape[0] - f.shape[0])), (0, max(0, g.shape[1] - f.shape[1]))), mode='edge')[:g.shape[0], :g.shape[1]]
    d = g - f; m = d > .075; m = nd.binary_closing(np.pad(m, 20), nd.generate_binary_structure(2, 1), iterations=11)[20:-20, 20:-20]; m = nd.binary_fill_holes(nd.binary_opening(m, iterations=3)); L, n = nd.label(m); t = nd.sum(m, L, range(1, n + 1)); m = L == int(np.argmax(t)) + 1
    return Image.fromarray((np.clip(nd.gaussian_filter(m.astype('float32'), 2.2) * 1.7 - .55, 0, 1) * 255).astype('uint8'))


def peca(P, x):
    """recorta uma figura e guarda com transparência"""
    import viva
    d = P / 'quadros/pecas'; d.mkdir(parents=True, exist_ok=True); q = P / f"quadros/{x['de']}.png"; im = Image.open(q if q.exists() and x.get('como') not in ('papel', 'forma') else P / f"pinturas/{x['de']}.jpg").convert('RGB'); w, h = im.size
    if x.get('como') == 'papel': c = x.get('corte', [0, 0, 1, 1]); A = Image.new('L', im.size, 0); z = (int(c[0] * w), int(c[1] * h), int(c[2] * w), int(c[3] * h)); A.paste(sem_papel(im.crop(z), im), z[:2])
    elif x.get('como') == 'escuro': A = no_escuro(im)
    elif x.get('como') == 'forma': A = Image.new('L', im.size, 255)          # o recorte é o próprio polígono, traçado à mão
    else: A = Image.open(viva.mascara(P, x['de'])).convert('L').resize(im.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(max(0, min(255, (v - 96) * 2.6))))
    if x.get('corte'): c = x['corte']; M = Image.new('L', im.size, 0); ImageDraw.Draw(M).rectangle((c[0] * w, c[1] * h, c[2] * w, c[3] * h), fill=255); A = ImageChops.multiply(A, M)
    if x.get('poligono'):
        M = Image.new('L', im.size, 0); ImageDraw.Draw(M).polygon([(a * w, b * h) for a, b in x['poligono']], fill=255)
        if x.get('miolo'): A = ImageChops.lighter(A, M.resize((w // 4, h // 4)).filter(ImageFilter.GaussianBlur(x['miolo'] / 6)).point(lambda v: int(max(0, min(255, (v - 200) * 5)))).resize((w, h), Image.BICUBIC))          # dentro do contorno, tudo opaco; só a beirada segue a forma do objeto
        A = ImageChops.multiply(A, M.filter(ImageFilter.GaussianBlur(x.get('macio', 2))))
    if x.get('maior', 1): from scipy import ndimage as nd; b = np.asarray(A) > 60; L, n = nd.label(b); t = nd.sum(b, L, range(1, n + 1)); A = Image.fromarray(np.where(nd.binary_dilation(L == int(np.argmax(t)) + 1, iterations=5), np.asarray(A), 0).astype('uint8'))
    if x.get('satura') is not None: from PIL import ImageEnhance; im = ImageEnhance.Color(im).enhance(x['satura'])
    if x.get('gama') or x.get('tom'): im = Image.fromarray((np.clip((np.asarray(im, 'float32') / 255) ** (1 / x.get('gama', 1)) * np.array(x.get('tom', [1, 1, 1]), 'float32'), 0, 1) * 255).astype('uint8'))
    im = im.convert('RGBA'); im.putalpha(A)
    if x.get('vira'): im = im.rotate(x['vira'], Image.BICUBIC, expand=True); A = im.getchannel('A')
    if not x.get('mantem'): im = im.crop(A.point(lambda v: 255 if v > 40 else 0).getbbox())
    if x.get('alto'): im = im.resize((round(im.width * x['alto'] / im.height), x['alto']), Image.LANCZOS)
    im.save(d / f"{x['id']}.png", compress_level=1); print('peça', x['id'], im.size)


def sem_papel(im, inteira):
    """quanto cada ponto se afasta da cor do papel"""
    a = np.asarray(im, 'float32') / 255; b = np.asarray(inteira, 'float32') / 255; papel = np.median(b[b.shape[0] // 4:b.shape[0] // 2, b.shape[1] // 6:b.shape[1] // 4].reshape(-1, 3), 0); d = np.sqrt(((a - papel) ** 2).sum(2)); verde = a[..., 1] - a[..., 2] - (papel[1] - papel[2]); verm = a[..., 0] - a[..., 1] - (papel[0] - papel[1])
    from scipy import ndimage as nd
    s = np.clip((np.maximum(d * .8, np.maximum(verde * 2.2, verm * 2)) - .13) / .12, 0, 1); s = nd.median_filter(s, 3); q = s > .45; v = nd.binary_fill_holes(q) & ~q; H, k = nd.label(v); t = nd.sum(v, H, range(1, k + 1)); s = np.where(np.isin(H, [i + 1 for i, z in enumerate(t) if z < 260]), 1, s)
    return Image.fromarray((nd.gaussian_filter(s, .8) * 255).astype('uint8'))


def main(P):
    P = pathlib.Path(P); X = json.loads((P / 'pinturas.json').read_text())['itens']; so = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    for x in X:
        if x.get('commons'): baixar(P, x)
    for x in X:
        if not x.get('so_fonte') and (not so or x['id'] in so): preparar(P, x, X)
    for x in json.loads((P / 'pinturas.json').read_text()).get('pecas', []):
        if not so or x['id'] in so: peca(P, x)
    mt = P / 'montagem.json'; usa = set()
    if mt.exists():                        # credita só o que aparece no vídeo
        M = json.loads(mt.read_text()); Y = json.loads((P / 'pinturas.json').read_text()); de = {k['id']: k['de'] for k in Y.get('pecas', [])}; usa = {q.get('quadro') for q in M['planos']} | {de.get(b.get('peca')) for q in M['planos'] for b in q.get('bonecos', [])} | set(Y.get('credita', []))
        for x in X:
            if x['id'] in usa: usa |= {x.get('base'), (x.get('cola') or {}).get('de')} | set((x.get('parede') or {}).get('quadros', []))
    c = [f"- {x['obra']}, {x['autor']}. {x['acervo']}. Domínio público. https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(x['commons'].replace(' ', '_'))}" for x in X if x.get('commons') and (not usa or x['id'] in usa)]
    (P / 'creditos.md').write_text('# Pinturas usadas\n\nTodas em domínio público, pela página de cada uma no Wikimedia Commons.\n\n' + '\n'.join(c) + '\n')


if __name__ == '__main__': main(sys.argv[1])
