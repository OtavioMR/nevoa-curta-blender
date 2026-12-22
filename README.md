# NÉVOA

Curta de animação 3D de survival horror, com 49 segundos, feito no **Blender 5.2** por um agente de IA (**Claude Code**) a partir de um pedido em linguagem natural.

[![Prévia](imagens/previa.gif)](https://otaviomr.github.io/nevoa-curta-blender/)

**▶ [Assistir o vídeo](https://otaviomr.github.io/nevoa-curta-blender/)** (no navegador, 1080p, com som) · **[Versão original](https://github.com/OtavioMR/nevoa-curta-blender/releases/download/v1.0/Nevoa.mp4)** (161 MB)

Um guarda-florestal foge por uma trilha na floresta, à noite, com um lampião. Uma luz vermelha acende na névoa atrás dele. Ele chega a uma cabana iluminada, mas já tem alguém lá dentro.

## Quem fez o quê

- **Direção e pedido:** [@OtavioMR](https://github.com/OtavioMR). A ideia, o clima desejado (inspirado em jogos de survival horror) e as decisões sobre o que entregar.
- **Execução:** Claude Code, com o modelo Claude Opus 5.6, controlando o Blender pelo conector oficial (MCP) e por scripts Python. Modelagem, animação, luz, câmeras, render, som e montagem foram feitos por código, sem edição manual.

O personagem, o cenário, a história e o som são originais; nenhum material de jogo foi usado.

## Tempo

| | |
|---|---|
| Do primeiro pedido ao vídeo pronto | cerca de **2h40** |
| Render final (nesse total) | cerca de 1h |
| Máquina | Ryzen 5 5600GT, 16 GB de RAM, RTX 5060 8 GB, Windows 11 |

## Números

| | |
|---|---|
| Duração | 49,1 s, 24 quadros/s, 1920×1080 (faixa de cinema 2.39:1) |
| Quadros | 1.178 (1.068 renderizados em 3D + 110 do título) |
| Planos | 9 + título |
| Código | cerca de 2.100 linhas em 33 scripts |
| Floresta | cerca de 1.100 árvores adultas, além de mudas, samambaias, pedras e folhas |
| Cabana | cerca de 200 mil faces, modelada tábua por tábua |
| Personagem | esqueleto, 24 expressões faciais, 15 mil fios de barba |
| Geometria visível por plano | 6 a 18 milhões de faces |

![Cenas](imagens/cena1.jpg)
![Cenas](imagens/cena4.jpg)
![Cenas](imagens/cena6.jpg)

## Nível de complexidade: alto

Reúne em um projeto só as etapas que um estúdio costuma dividir entre várias pessoas.

| Área | O que envolveu |
|---|---|
| Personagem | Corpo base remodelado, casaco, capa, cinto e barba gerados por código, materiais de tecido encerado e couro |
| Animação | Captura de movimento real adaptada ao esqueleto, passadas encadeadas sem repetição visível, pés travados no chão (deslize máximo de 9 mm), pêndulo no lampião |
| Simulação | Tecido do casaco e da capa em cada plano, respingos nas poças |
| Cenário | Relevo com trilha e poças, vegetação distribuída por instâncias, cabana, cerca, árvores secas próprias |
| Luz e câmera | Névoa volumétrica, luar, chama que tremula, câmera com tremor de mão, foco e desfoque de movimento |
| Desempenho | Sombras com malhas substitutas e descarte do que a câmera não vê: de cerca de 11 s para 2–4 s por quadro |
| Som | Vento, passos sincronizados, respiração, porta e trilha de tensão, tudo sintetizado em Python |
| Pós-produção | Correção de cor, brilho, grão, título animado e codificação |

![Personagem](imagens/personagem.jpg)
![Cabana](imagens/cabana.jpg)

## Como foi feito

1. **Preparação:** conector oficial do Blender e download de materiais livres.
2. **Personagem:** `personagem_base.py` → `casaco.py` → `personagem_final.py`.
3. **Cenário:** `biblioteca.py` → `floresta.py` → `cabana.py`.
4. **Animação:** `movimento.py` e `animar.py` aplicam a captura; `tecido.py` simula as roupas.
5. **Montagem:** `montar.py` junta tudo em um único arquivo, com luz, câmeras e efeitos.
6. **Render:** `render_rapido.py`, retomável, mantém a cena na placa de vídeo entre os quadros.
7. **Finalização:** `titulo.py`, `som.py` e `finalizar.py` (FFmpeg).
8. **Conferência:** `conferir_quadros.py` e `conferir_video.py` procuram quadros com defeito e validam o arquivo final.

A maior parte do trabalho foi de tentativa e correção: renderizar quadros de teste, olhar, ajustar. Entre os problemas corrigidos assim: capa rígida demais, mãos com o polegar errado, gesto que escondia o lampião, respiração que parecia um sorriso e filtro de cor que estourava a imagem.

## Limitações

- O rosto e o capuz não têm acabamento de estúdio, principalmente em close.
- O som foi conferido por medição (volume e espectro), não de ouvido.

## Sobre este repositório

Contém o vídeo, as imagens e os scripts. Os arquivos `.blend`, texturas, modelos e quadros renderizados ficaram de fora por serem pesados (vários GB). Por isso os scripts servem como referência do processo e não rodam sozinhos: dependem desses materiais, do Blender 5.2, do add-on MPFB, do FFmpeg e do Python com NumPy e Pillow.

### Arquivos do projeto

As cenas `.blend`, as texturas, as animações e o áudio (cerca de 1,4 GB) são guardados à parte, fora do GitHub. Para abrir em outro computador:

1. Instale o Blender 5.2.
2. Copie a pasta do projeto inteira, sem mudar a estrutura (os caminhos são relativos).
3. Abra `blend/Nevoa_filme.blend`.

Para rodar os scripts também são necessários FFmpeg, Python com NumPy e Pillow e, para refazer o personagem, o add-on MPFB.

## Créditos dos materiais livres

- [Poly Haven](https://polyhaven.com) (CC0): árvores vivas, samambaias, pedras, troncos, lampião, barris, cadeira e texturas.
- [MakeHuman / MPFB](https://static.makehumancommunity.org) (CC0): corpo base, olhos, dentes, calça, botas e capuz (remodelado).
- [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu): captura de corrida e freada. The database was created with funding from NSF EIA-0196217.
