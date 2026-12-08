# Percepção urbana em Brasília: modelo × pessoas

Projeto de pesquisa com o objetivo de comparar a percepção de um modelo de Inteligência Artificial com a percepção de pessoas sobre imagens de ruas de Brasília.

## Estrutura
- `src/`: amostragem das imagens, download, cálculo amostral e Grad-CAM com segmentação
- `outputs/`: manifestos da amostra (599 pontos, 1.198 imagens)
- `plataforma/`: plataforma de coleta par-a-par (https://percepcao-brasilia.netlify.app)
- `setup/`: correções do ambiente (ver ENVIRONMENT.md)

## Imagens
As imagens do Google Street View não estão no repositório, por causa dos termos de uso do Google.
Elas podem ser baixadas com `src/baixar_amostra.py` e uma chave própria da API.

## Créditos
A plataforma é uma adaptação de urban-perceptions (Muller et al.), sob licença MIT
(ver `plataforma/LICENSE-urban-perceptions`).

## Autoria
Letícia Pimentel Garcia, Universidade de Brasília. Orientação: Prof. Díbio L. Borges.