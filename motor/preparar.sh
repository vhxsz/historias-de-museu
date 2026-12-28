#!/bin/zsh
# Confere o que o motor precisa neste Mac. Sem opção, só mostra o que falta e o tamanho. Com --instalar, baixa e instala.   --python /caminho/python usa um Python que já tem tudo
CASA="${MOTOR_CASA:-$HOME/.motor-historias}"; mkdir -p "$CASA"; M="${0:A:h}"; faz=0; while (( $# )); do case $1 in --instalar) faz=1;; --python) echo "$2" > "$CASA/python"; shift;; esac; shift; done
falta=0; diz() { print -- "$1  $2"; [[ $1 == FALTA ]] && falta=1; true }
[[ $(uname) == Darwin ]] && diz ok "macOS $(sw_vers -productVersion)" || { echo "FALTA  este motor só roda no macOS (usa o Vision da Apple para recortar pessoas)"; exit 1 }
xcrun -f swiftc >/dev/null 2>&1 && diz ok "swiftc" || diz FALTA "swiftc: rode  xcode-select --install"
command -v ffmpeg >/dev/null && diz ok ffmpeg || { (( faz )) && brew install ffmpeg || diz FALTA "ffmpeg (Homebrew)" }
command -v whisper-cli >/dev/null && diz ok whisper-cli || { (( faz )) && brew install whisper-cpp || diz FALTA "whisper-cli (Homebrew, pacote whisper-cpp)" }
bom() { [[ -x "$1" ]] && "$1" -c "import numpy, scipy, PIL, torch" 2>/dev/null }
PY="$(cat "$CASA/python" 2>/dev/null)"
if bom "$PY"; then diz ok "Python: $PY"; elif (( faz )); then python3 -m venv "$CASA/venv" && "$CASA/venv/bin/pip" install numpy scipy pillow torch && echo "$CASA/venv/bin/python" > "$CASA/python"; bom "$CASA/venv/bin/python" && diz ok "Python instalado" || diz FALTA "Python com numpy, scipy, pillow e torch: a instalação falhou"; else diz FALTA "Python com numpy, scipy, pillow e torch (uns 150 MB)"; fi
if [[ -f "$CASA/ggml-small.bin" || -f "$HOME/.cache/hyperframes/whisper/models/ggml-small.bin" ]]; then diz ok "modelo do Whisper"; elif (( faz )); then curl -L --fail -o "$CASA/ggml-small.bin" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin || { rm -f "$CASA/ggml-small.bin"; diz FALTA "modelo do Whisper: download falhou" }; else diz FALTA "modelo do Whisper (uns 490 MB)"; fi
(( falta )) && { echo "Falta coisa. Diga os tamanhos à pessoa e, com o ok dela, rode com --instalar."; exit 1 }; echo "Pronto."
