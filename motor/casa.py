"""Onde o motor acha o que precisa: fonte, sons, músicas, modelo de ouvir a voz e programinhas do macOS. Nada aqui depende de marca, tema ou computador.
MOTOR_CASA (padrão ~/.motor-historias) guarda o Python, o modelo e os programas compilados · WHISPER_MODELO aponta outro modelo"""
import json, os, pathlib, subprocess, sys
SKILL = pathlib.Path(__file__).resolve().parents[1]; REC = SKILL / 'recursos'; CASA = pathlib.Path(os.environ.get('MOTOR_CASA', pathlib.Path.home() / '.motor-historias')); CASA.mkdir(parents=True, exist_ok=True)
FONTE = REC / 'league-spartan-800.woff2'
SERIFA = next((f for f in ('/System/Library/Fonts/Supplemental/BigCaslon.ttf', '/System/Library/Fonts/Supplemental/Georgia Bold.ttf') if pathlib.Path(f).exists()), str(FONTE))


def modelo():
    for m in (os.environ.get('WHISPER_MODELO'), CASA / 'ggml-small.bin', pathlib.Path.home() / '.cache/hyperframes/whisper/models/ggml-small.bin'):
        if m and pathlib.Path(m).exists(): return str(m)
    sys.exit('PAREI: falta o modelo do Whisper (ggml-small.bin). Rode motor/preparar.sh para ver o que falta.')


def achar_som(P, nome):
    """procura na pasta do vídeo e depois nos sons e músicas que vêm com a skill"""
    for a in (pathlib.Path(P) / nome, REC / 'som' / nome, REC / 'musica' / nome):
        if a.exists(): return a
    sys.exit(f'PAREI: não achei o som "{nome}" na pasta do vídeo nem em recursos/')


def programa(nome):
    """compila uma vez e guarda o programinha em Swift que usa o Vision do macOS"""
    import fcntl
    f, b = pathlib.Path(__file__).with_name(nome + '.swift'), CASA / nome
    with open(CASA / f'{nome}.trava', 'w') as t:
        fcntl.flock(t, fcntl.LOCK_EX)
        if not b.exists() or b.stat().st_mtime < f.stat().st_mtime: subprocess.run(['swiftc', '-O', '-suppress-warnings', str(f), '-o', str(b)], check=True)
    return b


def idioma(P): return json.loads((pathlib.Path(P) / 'roteiro.json').read_text()).get('idioma', 'pt')
