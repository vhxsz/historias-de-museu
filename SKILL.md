---
name: historias-de-museu
description: Faz vídeos verticais completos de 1 minuto (TikTok, Reels, Shorts) contando uma história real com pinturas de museu animadas, narração por IA, legenda palavra por palavra, trilha de orquestra e sons, tudo montado no próprio Mac. Use quando pedirem um vídeo sobre qualquer tema, assunto ou contexto neste estilo, um episódio novo de uma série, ou para refazer um plano de um vídeo já feito. Só roda em macOS.
effort: medium
---

# Histórias de museu

Uma história real e estranha, contada em 61 a 67 segundos por um narrador que ri e se espanta, com quadros famosos no papel de atores e um corte a cada 1,2 a 1,6 s, sempre em cima da palavra.

Serve para qualquer tema. O exemplo completo em `exemplo/` (a praga da dança de 1518) foi feito só com o que está aqui: copie a estrutura dele.

## O que precisa

- **macOS** com as ferramentas de linha de comando da Apple. O motor usa o Vision do sistema para recortar pessoas, achar rostos e ler os letreiros. Não roda em Windows, Linux nem num chat sem acesso ao computador.
- ffmpeg, whisper-cli e um Python com numpy, scipy, pillow e torch.
- Uma narração. O caminho testado é o ElevenLabs (modelo `eleven_v4`), por conector ou por chave. Áudio gravado por uma pessoa também serve.
- Internet para as pinturas (uns 15 MB por vídeo) e 4 GB livres no disco.

Na primeira vez: `motor/preparar.sh` só confere e mostra o tamanho do que falta. Se faltar algo, diga os tamanhos à pessoa e, com o ok dela, rode com `--instalar`. Se já houver um Python completo, `--python /caminho/python`.

## O comando

`M=<pasta desta skill>/motor/m`. Tudo roda por ele, com a pasta do vídeo. Nos programas, os arquivos deste vídeo ficam na pasta do vídeo; não altere `motor/` para resolver um caso só.

| Comando | O que faz |
|---|---|
| `$M voz_eleven <pasta>` | mostra o texto exato da narração e o custo, sem gastar |
| `$M alinha <pasta> audio.mp3` | acerta ritmo e pausas e acha o tempo de cada palavra |
| `$M tempo_estimado <pasta>` | tempo provisório, para montar as cenas antes da voz |
| `$M procurar_pintura folha saida.jpg "busca" "cat:Categoria" "ini:Começo" "arq:Nome.jpg"` | folha numerada só com obras livres do Wikimedia |
| `$M apoio/baixa <pasta>` | baixa as obras de `pinturas.json`, com pausa entre elas |
| `$M regua <pasta> saida.jpg obra:x0,y0,x1,y1:passo:escala …` | régua sobre a pintura, para achar olhos e contornos |
| `$M pecas <pasta>` | roda o `pecas.py`: recortes, placas e cenários |
| `$M montagem <pasta>` | roda o `montagem.py`: planos, título da abertura e sons |
| `$M folhas <pasta> <prefixo> [planos por folha]` | começo, meio e fim de cada plano |
| `$M montar <pasta> --quadro 0 7.5` | quadros prontos, com letras, em `saida/q_*.jpg` |
| `$M fecha <pasta> <nome>` | monta, sonoriza, exporta cheio e leve, faz capa e créditos e confere (4 a 5 min; rode em segundo plano) |

## Passo a passo

1. **Tema e fatos.** Procure um caso verdadeiro com três coisas: alguém numa situação absurda, algo a perder e um final inesperado. **Duas fontes por afirmação.** O que historiador discute, o vídeo diz que é discutido; o que só aparece em relato tardio fica de fora.
2. **Gancho.** Escreva dez e dê nota (`referencias/gancho-e-retencao.md`). O primeiro quadro, sem som, precisa se entender em um segundo.
3. **`roteiro.json`.** De 155 a 180 palavras, uma ideia por fala, como quem conta para um amigo. Em `ler`, a mesma fala com a emoção em inglês entre colchetes. Campos: `titulo`, `idioma`, `inicio`, `cauda`, `eleven.voz_id`, `grupos`, `falas` (`id`, `fala`, `ler`, `pausa`, `destaque`).
4. **Voz.** `$M voz_eleven <pasta>` mostra o texto. Pelo conector do ElevenLabs, mande esse texto exato para a geração de fala, primeiro só com a estimativa. **Diga o custo à pessoa e só gere com o ok dela.** Uma geração só: repetir cobra de novo. Voz que a pessoa ainda não ouviu precisa ser escolhida por ela. Baixe o áudio e rode `$M alinha`. Por chave: `ELEVENLABS_API_KEY` no ambiente e `--gravar`; nunca escreva a chave em arquivo.
5. **Elenco.** Procure pinturas da época e do lugar da história. **Um personagem, um rosto, o vídeo inteiro.** Prefira retrato claro, de frente, com olhos nítidos; figuras de corpo inteiro para as ações; uma vista da cidade para o cenário. Só domínio público ou CC0, com autor e obra em `pinturas.json`.
6. **Peças.** Régua para marcar olhos e contornos, depois `pecas.py` com as receitas de `motor/base.py` (`referencias/receitas.md`). Olhe a `conferir-pecas.jpg` antes de seguir.
7. **Montagem.** `montagem.py` com os blocos de `motor/cena.py`. Cada plano entra numa palavra: `'f05:trinta-0.04'`. Rode `$M folhas` e olhe todos os planos.
8. **Fechar.** `$M fecha`. Se o `conferir` der REPROVADO, corrija antes de mostrar. Depois **olhe** `saida/abertura.jpg` (os 3 primeiros segundos) e `saida/conferir.jpg`.
9. **Entregar.** Mande a versão leve, os créditos das obras e as fontes. Publicar é decisão da pessoa: não poste sem ela pedir.

## Conversa curta e esforço certo

Conversa longa relê tudo a cada passo, e quando enche ainda paga para se resumir. Por isso:

- **Um vídeo, uma conversa.** Terminou, o próximo tema começa em conversa nova. Se pedirem outro vídeo na mesma, avise e sugira abrir uma nova.
- **A conversa só coordena.** Cada etapa pesada roda num ajudante novo (ferramenta Agent, `subagent_type: "general-purpose"`), que começa limpo, lê só os arquivos da etapa, grava o resultado na pasta do vídeo e devolve até dez linhas.
- **`andamento.md`**, na pasta do vídeo, guarda a etapa feita, as decisões da pessoa, quem é cada personagem e a próxima ação. Atualize ao fim de cada etapa, em até 30 linhas. Para retomar noutra conversa, leia esse arquivo, não a conversa antiga.

| Etapa | Onde | `effort` | Lê | Deixa pronto |
|---|---|---|---|---|
| A. Fatos, gancho, roteiro, elenco (passos 1, 2, 3 e 5) | ajudante | `medium` | `referencias/gancho-e-retencao.md`, `exemplo/roteiro.json` | `fatos.md` com as fontes, `roteiro.json`, `pinturas.json` |
| B. Voz (4) | conversa, porque precisa do ok da pessoa | médio | texto e custo do `voz_eleven` | `voz/` |
| C. Peças e montagem (6 e 7) | **um** ajudante só, as cenas dependem das peças | **`xhigh`** | `andamento.md`, `roteiro.json`, `referencias/receitas.md`, `exemplo/` | `pecas.py`, `montagem.py`, folhas olhadas |
| D. Fechar e conferir (8) | conversa | médio | só o fim do registro, `abertura.jpg` e `conferir.jpg` | vídeo aprovado |

- O extra (`xhigh`) só entra em montar cena, refazer cena e código difícil do motor. Pesquisa, fatos, voz, conferência e agendamento ficam no médio.
- Mande cada ajudante ler também "O que não muda", e diga: não gere voz, não publique e não abra outros ajudantes.
- O `effort: medium` do topo vale só até o fim da resposta em que a skill foi carregada. Se a pessoa responder e o trabalho continuar, carregue a skill de novo.
- Correção pequena (posição, tamanho, uma palavra) é na conversa. Correção de cena maior volta para o ajudante da etapa C, se ele ainda existir.
- **Leia pouco:** saída longa vai para um arquivo e você olha só o fim (`> fecha.log 2>&1; tail -30 fecha.log`). Imagem pesa: cada folha se olha uma vez, e depois de um conserto só os planos que mudaram. Não abra `motor/*.py` inteiro, procure a função. Espere o `fecha` terminar em segundo plano, sem ficar consultando.
- Se não der para abrir ajudante ou escolher o esforço, faça as etapas na conversa e avise a pessoa.

## O que não muda

- **Primeiro quadro:** claro, rosto grande e título de até quatro palavras. Voz em até 0,3 s.
- **Faixa no alto só na capa e nos primeiros quadros** (até 3 s). Depois ela sai e não volta, nem no fim: o resto do vídeo é só cena e legenda. Número, data e aviso viram placa no meio da cena. O motor para se achar faixa depois disso.
- **Movimento leve:** pintura não incha, não torce e não ondula. Só o recorte inteiro anda, vira, pula ou entra. O rosto pisca e olha. Nos 3 primeiros segundos, só isso. O `conferir` reprova exagero.
- **Legenda** palavra por palavra, numa linha. Com `**BAIXA` ela ocupa de .715 a .775 da altura: nada importante ali. Placa e objeto terminam até .705. Ela começa quando a faixa da abertura sai e vai até a última palavra.
- **Fundo:** pedaço de pintura ou parede lisa com luz, trocando a cada plano. Nada de estampinha repetida. Figura escura sobre pintura escura some: ponha em fundo liso.
- **Gente cortada no peito** vai até o pé da tela ou fica atrás de `mesa()`.
- **Uma ação por plano e um som por ação.** Trilha única do começo ao fim, com o final da música junto do final da fala.
- **Sem violência na tela.** Nada de gente ferida.
- **Final** com uma escolha na voz e na legenda ("só olhava… ou caía na dança?"). O "comenta" vai na descrição do post.
- **Honestidade:** a voz é de IA. Ligue o aviso de conteúdo com IA nas redes. "Pinturas de museu em domínio público" e os créditos vão na descrição do post.

## Quando algo dá errado

| Sinal | Saída |
|---|---|
| Recorte veio com o fundo junto | `contorno=[...]` traçado na régua; sobra de cor na borda sai com `tira=[(r, g, b, tolerância)]` |
| Contorno com quinas | `liso=4` |
| Gravura virou mancha escura | `B.gravura(...)` e fundo liso |
| Wikimedia responde 429 | espere um minuto; não rode duas buscas ao mesmo tempo |
| Vídeo abaixo de 61 s ou devagar | mexa no texto, não na voz: 155 a 180 palavras |
| `MOVIMENTO FORTE` | diminua o gesto ou divida em passos |
| Fala não reconhecida no `conferir` | ouça aquele trecho antes de mexer; número por extenso e nome estrangeiro confundem |
