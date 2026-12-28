"""Junta imagem e som no MP4 final (1080x1920, 24 q/s, ~9-10 Mbps, -14 LUFS).
uso: $M exportar.py <pasta> <nome.mp4> [--leve]   (--leve: ~3 Mbps, para mandar pelo Telegram ou ver no 4G)"""
import json, pathlib, subprocess, sys
P = pathlib.Path(sys.argv[1]).resolve(); s = P / 'saida' / sys.argv[2]; leve = '--leve' in sys.argv
if json.loads((P / 'voz/tempo.json').read_text()).get('estimado') or not (P / 'voz/voz.wav').exists(): sys.exit('PAREI: a voz ainda não foi gravada (tempo provisório). Vídeo sem voz não sai daqui.')
v = ['-crf', '23', '-maxrate', '3500k', '-bufsize', '7M', '-preset', 'medium'] if leve else ['-crf', '19', '-maxrate', '10M', '-bufsize', '18M', '-preset', 'slow']
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(P / 'saida/imagem.mov'), '-i', str(P / 'saida/som.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', *v, '-profile:v', 'high', '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-g', '48', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', str(s)], check=True)
print(s.name, f'{s.stat().st_size / 1e6:.1f} MB')
