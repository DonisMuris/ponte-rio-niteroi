# Acidentes na Ponte Rio-Niterói

[![Pipeline](https://github.com/DonisMuris/ponte-rio-niteroi/actions/workflows/ci.yml/badge.svg)](https://github.com/DonisMuris/ponte-rio-niteroi/actions/workflows/ci.yml)

Estudo sobre onde, quando e em que sentido acontecem os acidentes na Ponte, com 5.175 ocorrências registradas pela concessionária entre 2015 e 2026 e publicadas pela ANTT. Boa parte do trabalho foi o tratamento: o CSV mistura vocabulários e o critério de registro mudou três vezes no período.

![Troca de vistas: os mesmos pontos se reorganizam por km, hora × dia, natureza, ano e hora](docs/img/vistas.gif)

<sub>Cada ponto é uma ocorrência. Ao trocar de vista, o mesmo ponto muda de lugar.</sub>

## Resultados

| Resultado | Base |
|---|---|
| O pico é às 7h no sentido Rio e às 18h no sentido Niterói, acompanhando o movimento pendular | bootstrap por dia, IC 95% fora do zero ([A4](docs/analises.md#a4)) |
| O km 322, na cabeceira de Niterói, tem 20% das ocorrências, 2,8 vezes a mediana por km | χ² contra distribuição uniforme ([A3](docs/analises.md#a3)) |
| Colisão traseira é a natureza mais comum, mas atropelamento e queda de moto, raros, têm vítima em 80% dos casos ou mais | intervalo de Wilson ([A6](docs/analises.md#a6)) |
| O total anual não é comparável entre anos: o "sem vítima" infla em 2017–18, o km era inteiro até 2020 e as cabeceiras viraram "acesso" em 2021 | [mudanças de registro](docs/dados.md#três-mudanças-de-registro) |

## Dashboard

| Vista | Pergunta | Forma |
|---|---|---|
| Onde (km) | Qual trecho concentra? | pontos ao longo da Ponte, Niterói acima e Rio abaixo; 1 km por coluna quando o período inclui anos até 2020 |
| Hora do dia | Em que horário, em cada sentido? | perfil espelhado, os dois sentidos no mesmo eixo |
| Hora × dia | O dia da semana muda o padrão? | matriz 24 × 7, altura da pilha como contagem |
| Natureza | O que fere mais? | contagem e % com vítima com intervalo |
| Ano | Está piorando? | só o trecho comum (km 322–334), com vítima em destaque e as mudanças de registro marcadas |

Abaixo das vistas fica a diferença entre os sentidos por hora, com intervalo de 95%. Os filtros vão para a URL, cada vista tem uma tabela equivalente e o layout se ajusta ao celular.

| Filtros, recalculados no navegador com DuckDB-WASM | Arraste sobre a Ponte para filtrar um trecho |
|---|---|
| ![Filtros: sentido Rio, só com vítima, a partir de 2021](docs/img/filtros.gif) | ![Arraste na vista por km seleciona do km 323 ao 329](docs/img/arraste.gif) |

## Dados

| Fonte | Uso |
|---|---|
| [ANTT, acidentes da Ecoponte](https://dados.antt.gov.br/dataset/acidentes-rodovias) | base; 5.769 registros, 5.175 após o tratamento |
| [ANTT, contadores SAT](https://dados.antt.gov.br/dataset/volume-sat) | só perfil; os sensores ficam nas alças, então não há taxa nem risco |
| notícias | interdições conferidas na matéria de origem |

[docs/dados.md](docs/dados.md) descreve fontes, tratamento e limites. [docs/analises.md](docs/analises.md) traz os testes por trás de cada gráfico. Os dois são gerados pelo código.

## Como rodar

Requer Python 3.11+, Node 18+ e `make`.

```bash
pip install -r requirements.txt && npm ci
make all   # baixa da ANTT conferindo o sha256, trata, gera os docs e faz o build
make dev   # dashboard em http://localhost:3000
```

O dashboard não está publicado. O GitHub Actions refaz o processo a cada push, do download ao build, e falha se a ANTT trocar um arquivo ou se alguma conclusão dos docs deixar de valer.

```
etl/baixar.py   download pela API do portal, conferido por data/fontes.json
etl/build.py    normalização (DuckDB) e bootstrap → src/data/
etl/perfil.py   perfil, testes e asserts → docs/dados.md, docs/analises.md
src/            dashboard (Observable Framework, canvas, DuckDB-WASM)
```

## Uso dos dados

Os dados são públicos, abertos pela ANTT sob a licença [Creative Commons Atribuição](http://www.opendefinition.org/licenses/cc-by). Aqui eles foram modificados (normalização e filtros descritos em [docs/dados.md](docs/dados.md)). O CSV não tem nome, placa ou documento de envolvidos, e o repositório não guarda cópia dos dados: o código baixa da fonte e só agregados aparecem nos docs. As interdições citam a matéria de origem por link. Sem vínculo com a ANTT ou com a concessionária. O código está sob a licença [MIT](LICENSE).
