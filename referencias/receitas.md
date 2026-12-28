# Receitas

As opções completas estão no topo de `motor/base.py`, `motor/cena.py`, `motor/palco.py` e `motor/montar.py`.

## `pecas.py`

| Receita | Para quê |
|---|---|
| `B.prontas()` | raios, brilho, fumaça, moeda, confete, gota, seta, mesa, medalha, vela, explosão |
| `B.faixas(cor)` | faixa do título da abertura, na cor do episódio |
| `B.gente(nome, obra, olhos=[(x, y, meia largura, meia altura, inclinação)])` | pessoa recortada que pisca |
| `… contorno=[...]`, `tira=`, `liso=`, `fora=`, `muda=` | recorte à mão, limpar borda, arredondar, tirar pedaço, trocar cor |
| `B.gravura(nome, obra, contorno=[...])` | figura de gravura em papel |
| `B.fundo(nome, cor)` | parede lisa com luz |
| `B.cena(nome, obra, (x0, y0, x1, y1))` | pedaço de pintura em pé, 9:16 |
| `B.placa`, `B.cartaz`, `B.carimbo` | número, aviso, papel antigo, carimbo |
| `B.folha('conferir-pecas.jpg')` | grava as medidas e mostra tudo. **Sempre no fim** |

Pontos são sempre da pintura em `quadros/`, na escala da régua.

## `montagem.py`

- `mu = quem('mulher', (meio dos olhos), [(olho 1), (olho 2)], raio da íris)` e depois `mu(X, Y, E, G, olhar=[(dx, dy, de, até)], pisca=[(de, até)])`. X e Y são o lugar dos olhos na tela, de 0 a 1. E é o tamanho.
- `p('p05', 'f02:palavra-0.04', **FUNDO('azul', 1.0), bonecos=..., **BAIXA)`. Palavra repetida na mesma fala: `f03:sem#2`.
- Objetos: `solta`, `larga`, `cai`, `brota`, `carimba`, `SOBE`, `raios`, `lagrimas`, `fumaca`, `mesa`, `festa`, `chuva`, `vela`.
- Título da abertura: `T1 = faixa([('NÃO PARAVA', 150, 'branco'), ('DE DANÇAR', 160, 'ouro')], de=0, ate='f01:e-0.04')` e `pano(T1)` só nos planos até ali. Em nenhum outro lugar do vídeo.
- `fecha(['-f01:e'])` grava os planos e começa a legenda naquela palavra, quando a faixa sai.
- Som: `no('p07', .22)` é o instante de 22% do plano. `pop`, `toc`, `papel`, `gole`, `sino`, `vento`, `fx`. `trilha('rei-da-montanha.mp3', [148.0, 'f14:dança'], sons)` faz o segundo 148 da música cair naquela palavra.

## Ideias que funcionam

- Entrar pela lateral, objeto que cai com um quique, placa que troca de número ("DIA 1", "DIA 6").
- Dois personagens atrás da mesma mesa, um olhando para o outro.
- A solução dita na fala aparece num papel ("RECEITA: DANÇAR MAIS").
- Carimbo que bate em cima da palavra que desmente a cena.
- Figuras de corpo inteiro pulando e balançando inteiras, uma fora do tempo da outra.
- O último plano volta ao primeiro personagem, agora com festa.
