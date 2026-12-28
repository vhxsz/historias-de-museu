"""fila.py <nome> [espera] -- comando ...   um de cada vez: quem pede o mesmo nome espera a vez (wikimedia, render). espera = segundos de folga antes de soltar"""
import fcntl, subprocess, sys, time
i = sys.argv.index('--'); nome = sys.argv[1]; folga = float(sys.argv[2]) if i > 2 else 0
import pathlib; q = pathlib.Path.home() / '.motor-historias'; q.mkdir(exist_ok=True)
with open(q / f'.fila-{nome}', 'w') as t:
    t0 = time.time(); fcntl.flock(t, fcntl.LOCK_EX); w = time.time() - t0
    if w > 2: print(f'[fila {nome}: esperou {w:.0f} s]', flush=True)
    r = subprocess.run(sys.argv[i + 1:]).returncode; time.sleep(folga)
sys.exit(r)
