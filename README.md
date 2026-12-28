# Histórias de Museu

Skill para o Claude Code que faz vídeos verticais de 1 minuto (TikTok, Reels, Shorts) contando histórias reais com pinturas de museu animadas, narração por IA, legenda palavra por palavra, música de orquestra e sons.

## Instalar

Só funciona em **Mac**.

```bash
git clone https://github.com/vhxsz/historias-de-museu.git ~/.claude/skills/historias-de-museu
```

Depois, veja o que falta no computador (só mostra, não instala nada):

```bash
~/.claude/skills/historias-de-museu/motor/preparar.sh
```

Se faltar algo, rode de novo com `--instalar`. Num Mac sem nada são uns 640 MB, mais o ffmpeg e o whisper-cpp.

## Usar

Abra o Claude Code e peça: "faz um vídeo sobre a guerra dos emus". Ele pesquisa, escreve, mostra o custo da voz, monta e confere o vídeo.

A voz precisa de uma conta no ElevenLabs. Um áudio gravado por uma pessoa também serve.

## O que tem aqui

- `SKILL.md`: o passo a passo e as regras
- `motor/`: os programas
- `recursos/`: fonte, músicas, sons e peças, com a origem de cada um em `LICENCAS.md`
- `referencias/`: gancho, retenção e receitas de cena
- `exemplo/`: um vídeo completo, a praga da dança de 1518
