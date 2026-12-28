"""baixa e prepara só o que falta, com pausa entre os arquivos: baixa.py <pasta>"""
import sys,json,pathlib,time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1])); import pintura
P=pathlib.Path(sys.argv[1]); X=json.loads((P/'pinturas.json').read_text())
for x in X['itens']:
    if (P/f"pinturas/{x['id']}.jpg").exists(): continue
    try: pintura.baixar(P,x); pintura.preparar(P,x,X)
    except SystemExit as e: print('FALHOU',e)
    except Exception as e: print('ERRO',x['id'],type(e).__name__,e)
    time.sleep(4)
