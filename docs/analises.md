# Análises
> Gerado por `etl/perfil.py`. Cada análise testa se o dado aguenta um gráfico antes de desenhá-lo; um `assert` derruba o build se a conclusão deixar de valer.

| # | Pergunta | Resultado | No dashboard |
|---|---|---|---|
| [A1](#a1) | A série anual é comparável? | Não pelo total: o sem vítima infla em 2017–18 | Vista por ano destaca com vítima |
| [A2](#a2) | Qual resolução o km suporta? | 1 km até 2020; 0,5 km depois | Vista por km troca a largura da coluna |
| [A2b](#a2b) | O trecho coberto é o mesmo? | Não: em 2021 as cabeceiras viram acesso | Anos comparados só no km 322–334 |
| [A3](#a3) | Existe trecho crítico? | km 322: 2,8× a mediana | Vista por km |
| [A4](#a4) | Os sentidos têm o mesmo horário? | Não: pico às 7h (Rio) e às 18h (Niterói), fora do ruído | Vista por hora e gráfico da diferença |
| [A5](#a5) | O dia da semana importa? | Sim: sexta 66% acima de domingo | Vista hora × dia |
| [A6](#a6) | Que natureza fere mais? | As raras: atropelamento e queda de moto | Vista por natureza, com % e IC |
| [A7](#a7) | Os dias são independentes? | Não: dispersão 1,33 | Justifica o bootstrap de A4 |
| [A8](#a8) | Há tendência? | A contagem sobe (τ = 0,81), mas sem exposição | Sem linha de tendência nem taxa |
| [A9](#a9) | Dá para calcular taxa? | Não: o SAT não mede o tabuleiro | Nenhum gráfico usa taxa ou risco |

<a id="a1"></a>

## A1. A série anual é comparável?

| Ano | Total | Com vítima | Sem vítima | % com vítima |
|---|---|---|---|---|
| 2015 | 263 | 125 | 138 | 48% |
| 2016 | 250 | 153 | 97 | 61% |
| 2017 | 774 | 204 | 570 | 26% |
| 2018 | 779 | 216 | 563 | 28% |
| 2019 | 291 | 152 | 139 | 52% |
| 2020 | 411 | 212 | 199 | 52% |
| 2021 | 316 | 139 | 177 | 44% |
| 2022 | 334 | 166 | 168 | 50% |
| 2023 | 439 | 232 | 207 | 53% |
| 2024 | 448 | 263 | 185 | 59% |
| 2025 | 489 | 294 | 195 | 60% |
| 2026 | 381 | 238 | 143 | 62% |

χ² de homogeneidade (vítima × ano): χ² = 378,3, gl = 11, p < 0,001, V = 0,27. O sem vítima salta em 2017–18 sem salto equivalente no com vítima: mudança de critério, não de risco.

<a id="a2"></a>

## A2. Qual resolução o km suporta?

| Ano | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| km inteiro | 65% | 40% | 51% | 46% | 44% | 45% | 5% | 3% | 3% | 2% | 2% | 1% |

Até 2020, 48% dos registros têm km inteiro; depois, 3%. Em faixas de 0,5 km, o km inteiro cria picos falsos.

<a id="a2b"></a>

## A2b. O trecho coberto é o mesmo todo ano?

| Ano | km mín. | km máx. | Nas pontas | No miolo (322–334) |
|---|---|---|---|---|
| 2015 | 321,00 | 334,00 | 65 | 198 |
| 2016 | 321,00 | 334,00 | 50 | 200 |
| 2017 | 321,00 | 334,00 | 175 | 599 |
| 2018 | 321,00 | 335,00 | 145 | 634 |
| 2019 | 321,00 | 334,00 | 47 | 244 |
| 2020 | 321,00 | 334,00 | 67 | 344 |
| 2021 | 322,09 | 334,00 | 3 | 313 |
| 2022 | 322,09 | 333,62 | 0 | 334 |
| 2023 | 322,09 | 333,62 | 0 | 439 |
| 2024 | 322,09 | 333,62 | 0 | 448 |
| 2025 | 322,09 | 333,62 | 0 | 489 |
| 2026 | 322,09 | 333,62 | 0 | 381 |

As pontas caem de 20% para 0,1% em 2021, quando surgem os registros de acesso (2020: 52, 2021: 103, 2022: 79, 2023: 85, 2024: 89, 2025: 101, 2026: 78). As cabeceiras mudaram de rótulo; não deixaram de ter acidentes.

<a id="a3"></a>

## A3. Existe trecho crítico?

| km | 322 | 323 | 324 | 325 | 326 | 327 | 328 | 329 | 330 | 331 | 332 | 333 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Total | 476 | 239 | 212 | 150 | 189 | 160 | 158 | 166 | 195 | 142 | 145 | 172 |
| Niterói | 320 | 166 | 122 | 59 | 112 | 113 | 90 | 77 | 106 | 94 | 75 | 98 |
| Rio | 156 | 73 | 90 | 91 | 77 | 47 | 68 | 89 | 89 | 48 | 70 | 74 |

2021 em diante, miolo comum. Contra distribuição uniforme: χ² = 460,1, gl = 11, p < 0,001. O km 322 tem 20% das ocorrências, 2,8 vezes a mediana por km, nos dois sentidos.

<a id="a4"></a>

## A4. Os dois sentidos têm o mesmo perfil horário?

χ² de independência (hora × sentido): χ² = 298,1, gl = 23, p < 0,001, V = 0,24. Pico no sentido Rio às 7h e no sentido Niterói às 18h.

Diferença de participação por hora (Niterói − Rio), com IC 95% por bootstrap de dias (2.000 réplicas, calculado em `build.py`). O dia é a unidade reamostrada porque acidentes do mesmo dia não são independentes ([A7](#a7)). Intervalo fora do zero: sentido Rio às 6h, 7h, 8h, 9h, 10h; sentido Niterói às 14h, 16h, 17h, 18h, 19h, 20h, 21h, 22h.

<details><summary>Diferença e intervalo por hora</summary>


| Hora | Diferença (p.p.) | IC 95% |
|---|---|---|
| 0h | 0,3 | -0,3 a 0,9 |
| 1h | 0,5 | -0,1 a 1,1 |
| 2h | 0,3 | -0,2 a 0,8 |
| 3h | -0,2 | -0,8 a 0,3 |
| 4h | 0,4 | -0,3 a 1,0 |
| 5h | -0,9 | -1,8 a 0,1 |
| 6h | -2,9 | -4,2 a -1,7 |
| 7h | -6,4 | -8,0 a -5,0 |
| 8h | -5,4 | -6,8 a -3,9 |
| 9h | -1,9 | -3,1 a -0,6 |
| 10h | -2,0 | -3,3 a -0,6 |
| 11h | -0,7 | -2,0 a 0,5 |
| 12h | -0,2 | -1,4 a 1,0 |
| 13h | 1,2 | -0,1 a 2,4 |
| 14h | 1,2 | 0,1 a 2,4 |
| 15h | 0,9 | -0,5 a 2,1 |
| 16h | 1,9 | 0,5 a 3,3 |
| 17h | 2,8 | 1,5 a 4,2 |
| 18h | 4,7 | 3,5 a 5,9 |
| 19h | 3,4 | 2,2 a 4,6 |
| 20h | 1,0 | 0,0 a 1,9 |
| 21h | 0,9 | 0,1 a 1,6 |
| 22h | 1,2 | 0,3 a 2,1 |
| 23h | 0,0 | -0,7 a 0,8 |

</details>

<a id="a5"></a>

## A5. O dia da semana importa?

|  | seg | ter | qua | qui | sex | sáb | dom |
|---|---|---|---|---|---|---|---|
| Acidentes por dia do calendário | 1,33 | 1,19 | 1,24 | 1,30 | 1,55 | 1,20 | 0,93 |

Contra o esperado pelo calendário: χ² = 97,6, gl = 6, p < 0,001. Sexta tem 66% a mais por dia que domingo.

<a id="a6"></a>

## A6. Que natureza fere mais?

| Natureza | Ocorrências | % com vítima | IC 95% (Wilson) | Mortos |
|---|---|---|---|---|
| Colisão traseira | 2.454 | 40% | 38% a 42% | 15 |
| Colisão lateral | 1.031 | 42% | 39% a 45% | 3 |
| Queda de moto ou bicicleta | 567 | 80% | 77% a 83% | 3 |
| Choque com objeto ou veículo parado | 543 | 54% | 49% a 58% | 13 |
| Engavetamento | 428 | 32% | 28% a 36% | 1 |
| Capotamento ou tombamento | 70 | 60% | 48% a 71% | 0 |
| Atropelamento | 47 | 89% | 77% a 95% | 5 |
| Outros | 35 | 54% | 38% a 70% | 0 |

Volume e gravidade apontam para lados opostos: a colisão traseira é a mais frequente e das menos graves; atropelamento e queda de moto são raros e quase sempre ferem.

<a id="a7"></a>

## A7. Os dias são independentes?

Média de 1,25 acidentes por dia, variância de 1,67: índice de dispersão 1,33 (Poisson = 1). Os acidentes se agrupam em dias ruins; um intervalo que supõe Poisson ficaria estreito demais, por isso A4 reamostra dias.

<a id="a8"></a>

## A8. Há tendência recente?

Com vítima no miolo comum, 2019 a 2025: 2019: 121, 2020: 180, 2021: 137, 2022: 166, 2023: 232, 2024: 263, 2025: 294. τ de Kendall = 0,81, p = 0,011. Sem volume de tráfego anual, não dá para separar mais risco de mais tráfego ou de registro mais completo.

<a id="a9"></a>

## A9. Dá para calcular taxa por veículo?

Não. Só 3 dos 16 sensores SAT ficam na rodovia, cada um mede uma faixa, e nenhum cobre os acidentes antes de 2024. Um índice de lentidão nos acessos foi testado e descartado: o contador diário não enxerga uma interdição de 30 minutos.
