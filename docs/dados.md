# Dados: fontes e tratamento
> Gerado por `etl/perfil.py` a partir do dado. Não edite à mão: rode `make docs`.

## Fontes

| Fonte | O que é uma linha | Período | Tamanho | Uso no projeto |
|---|---|---|---|---|
| [ANTT · Acidentes Ecoponte](https://dados.antt.gov.br/dataset/acidentes-rodovias) | uma ocorrência registrada pela concessionária | 06/2015 a 09/2026 | 5.769 linhas, CSV cp1252 | base do dashboard |
| [ANTT · Contadores SAT](https://dados.antt.gov.br/dataset/volume-sat) | volume de um dia, por sensor, sentido e faixa de velocidade | 01/2024 a 10/2026 | 251.911 linhas, 16 sensores | Só perfil: não mede o tabuleiro ([A9](analises.md#a9)) |
| Notícias · Interdições | um evento conferido na matéria de origem | 2021 a 2026 | 3 eventos | Amostra curada, nunca total |

Licença CC BY. Coleta em 29/11/2026; tamanho e sha256 de cada arquivo em [`data/fontes.json`](../data/fontes.json). `make baixar` descobre a URL pela API do portal e avisa se a ANTT trocou o arquivo.

## Do CSV ao gráfico

```mermaid
flowchart LR
  E0["CSV da ANTT<br/><b>5.769</b>"]
  E1["Só acidentes de trânsito<br/><b>5.763</b>"]
  E2["Com um sentido definido<br/><b>5.755</b>"]
  E3["Na pista principal (km 321 a 335)<br/><b>5.175</b>"]
  E0 -- "−6: não é acidente de trânsito" --> E1
  E1 -- "−8: sentido vazio ou “Todos”" --> E2
  E2 -- "−580: acessos, ou km ausente ou inválido" --> E3
  E3 --> P[("ocorrencias.parquet")]
```

5.175 ocorrências (90% do CSV) chegam ao dashboard. Fica fora o que não é acidente de trânsito, o que não tem sentido definido e o que está nas alças de acesso.

## Problemas e tratamento

| Problema | Evidência no dado | Tratamento | Como é conferido |
|---|---|---|---|
| API da ANTT incompleta | devolve 3.500 linhas e troca dia e mês | ler o CSV completo, data em `dd/mm/aaaa` | `assert` sem data ou hora nula |
| Codificação | CSV em cp1252 | conversão explícita para UTF-8 | — |
| Sentido em dois vocabulários | Norte (2.425), Sul (1.750), Decrescente (819), Crescente (767), Todos (7), (vazio) (1) | Norte e Decrescente = Niterói; Sul e Crescente = Rio | perfil horário: r = 0,95 e 0,93; pares trocados, 0,51 e 0,56 |
| Tipo de acidente | 55 grafias (`Colisão - Traseira`, `Colisão traseira`…) | 8 naturezas por regras versionadas | `assert` de 8 classes |
| Rótulo de vítima | 10 grafias (`com vítima`, `Com vítima`, `ac02`…) | vítima = feridos + mortos > 0 | coincide com os rótulos legíveis |
| Formato do km | `327,28`, `322.255`, `322+255` | um parser para os três | km fora de 321–335 sai na linhagem |

## Três mudanças de registro
A série anual lida sem cuidado erra em três pontos. Cada um vira uma regra no dashboard.

| Quando | O que mudou | Evidência | Como o dashboard lida |
|---|---|---|---|
| 2017–2018 | registro de acidentes sem vítima infla | sem vítima: 97 em 2016; 570 e 563; 139 em 2019 | vista por ano destaca com vítima ([A1](analises.md#a1)) |
| até 2020 | km anotado como inteiro | 48% com km inteiro, contra 3% depois | 1 km por coluna se o período inclui esses anos ([A2](analises.md#a2)) |
| 2021 | cabeceiras passam a ser registradas como acesso | pontas: 20% → 0,1%, enquanto surgem registros de acesso | anos comparados só no km 322–334 ([A2b](analises.md#a2b)) |

## O que o dado não sustenta
- Taxa ou risco: não há volume de tráfego do tabuleiro, só contagem de registros ([A9](analises.md#a9)).
- Duração de interdição e atraso: o CSV não tem hora de liberação, e o SAT é diário e fica nas alças.
- Causa: o estudo descreve padrões de registro, não explica por que os acidentes acontecem.

## Interdições noticiadas
Não há base aberta de interdições. A lista traz só eventos conferidos na matéria de origem.

| Início | Sentido | Motivo | Até a liberação | Fonte |
|---|---|---|---|---|
| 2021-09-21 14:40 | ambos | vento | 41 min | [matéria](https://www.em.com.br/app/noticia/nacional/2021/09/21/interna_nacional,1307670/ventos-de-mais-de-70-km-h-atingem-o-rio-e-interditam-ponte-rio-niteroi.shtml) |
| 2022-11-14 18:25 | ambos | colisão de navio | 188 min | [matéria](https://agenciabrasil.ebc.com.br/geral/noticia/2022-11/apos-colisao-de-navio-ponte-rio-niteroi-e-totalmente-liberada) |
| 2026-04-02 17:56 | ambos | vento | 33 min | [matéria](https://cidadedeniteroi.com/transito/ponte-rio-niteroi-interditada-veja-o-impacto-dos-ventos-fortes-na-saida-do-feriado/) |

## Perfil das colunas
<details><summary>Acidentes (ANTT): tipo, cardinalidade e vazios</summary>


| Coluna | Tipo | Distintos | Vazios | Faixa ou valores mais comuns |
|---|---|---|---|---|
| `data` | temporal (dia) | 2.904 | 0 | `15/07/2017`, `21/12/2017`, `30/06/2017` |
| `horario` | temporal cíclica (hora) | 1.312 | 0 | `16:24:00`, `16:47:00`, `18:21:00` |
| `n_da_ocorrencia` | identificador | 177 | 0 | `15`, `25`, `23` |
| `tipo_de_ocorrencia` | nominal | 10 | 0 | `sem vítima`, `com vítima`, `Com vítima` |
| `km` | quantitativa contínua (posição linear) | 454 | 0 | 0 a 335 |
| `trecho` | nominal | 42 | 0 | `BR-101/RJ`, `PT`, `Acesso N ` |
| `sentido` | nominal | 5 | 1 linha(s) | Norte (2.425), Sul (1.750), Decrescente (819), Crescente (767), Todos (7), (vazio) (1) |
| `tipo_de_acidente` | nominal, alta cardinalidade | 55 | 0 | `Colisão - Traseira`, `Colisão traseira`, `Colisão lateral no mesmo sentido` |
| `automovel` | discreta (veículos) | 9 | 0 | 0 a 9 |
| `bicicleta` | discreta (veículos) | 2 | 0 | 0 a 1 |
| `caminhao` | discreta (veículos) | 5 | 0 | 0 a 4 |
| `moto` | discreta (veículos) | 4 | 0 | 0 a 3 |
| `onibus` | discreta (veículos) | 4 | 0 | 0 a 3 |
| `outros` | discreta (veículos) | 4 | 0 | 0 a 3 |
| `tracao_animal` | discreta (veículos) | 1 | 0 | 0 a 0 |
| `transporte_de_cargas_especiais` | discreta (veículos) | 1 | 0 | 0 a 0 |
| `trator_maquinas` | discreta (veículos) | 1 | 0 | 0 a 0 |
| `utilitarios` | discreta (veículos) | 3 | 0 | 0 a 2 |
| `ilesos` | discreta (pessoas) | 17 | 0 | 0 a 51 |
| `levemente_feridos` | discreta (pessoas) | 15 | 0 | 0 a 17 |
| `moderadamente_feridos` | discreta (pessoas) | 6 | 0 | 0 a 5 |
| `gravemente_feridos` | discreta (pessoas) | 5 | 0 | 0 a 4 |
| `mortos` | discreta (pessoas) | 3 | 0 | 0 a 2 |
| `tipo_de_pista` | nominal | 1 | 72,5% | (vazio) (4.183), Principal (1.586) |

</details>

<details><summary>Contadores SAT (ANTT): colunas e sensores</summary>


| Coluna | Tipo | Distintos | Vazios | Faixa ou valores mais comuns |
|---|---|---|---|---|
| `concessionaria` | nominal | 1 | 0 | ECOVIAS PONTE (251.911) |
| `identificador` | nominal (sensor) | 16 | 0 | `SAT R3`, `SAT R5 B`, `SAT N3` |
| `rodovia` | nominal (nome do acesso) | 16 | 0 | `Acesso R3`, `Acesso R5B`, `Acesso N 03` |
| `uf` | nominal | 1 | 0 | RJ (251.911) |
| `km_m` | quantitativa contínua | 10 | 0 | 0,40 a 334,38 |
| `municipio` | nominal | 2 | 0 | Rio de Janeiro (151.224), Niterói (100.687) |
| `tipo_de_pista` | nominal | 1 | 0 | Principal (251.911) |
| `latitude` | espacial | 14 | 0 | `-22.888018`, `-22.880072`, `-22.881500` |
| `longitude` | espacial | 14 | 0 | `-43.216701`, `-43.113773`, `-43.217874` |
| `data_de_passagem` | temporal (dia) | 1.032 | 0 | `14/11/2024`, `29/11/2024`, `24/01/2025` |
| `sentido_da_passagem` | nominal | 2 | 0 | Crescente (135.915), Decrescente (115.996) |
| `faixa_da_passagem` | ordinal (faixa da pista) | 2 | 0 | 1 (207.717), 2 (44.194) |
| `faixa_de_velocidade` | ordinal (8 classes) | 8 | 0 | 21 - 50 KM/h (45.911), 51 - 80 KM/h (45.847), 81 - 100 KM/h (42.841), 101 - 120 KM/h (33.129), <= 20 KM/h (31.857), 121 - 140 KM/h (22.357), > 160 KM/h (16.283), 141 - 160 KM/h (13.686) |
| `tipo_de_veiculo` | nominal | 3 | 0 | Veículo leve (87.210), Veículo pesado (85.296), Moto (79.405) |
| `volume_total` | discreta (contagem agregada) | 14.074 | 0 | 1 a 32.803 |

16 sensores: 13 em alças (km abaixo de 2) e 3 na rodovia (SAT N3, SAT R2 A, SAT R2 B). Todos medem uma única faixa.

| Sensor | km | Município | Sentido | Faixa | Dias com dado | Veículos/dia |
|---|---|---|---|---|---|---|
| SAT N1 | 0.800 | Niterói | Crescente | 1 | 1.032 | 16.965 |
| SAT N2 | 0.800 | Niterói | Decrescente | 1 | 1.032 | 16.829 |
| SAT N3 | 321.600 | Niterói | Crescente | 1 | 946 | 28.708 |
| SAT N4 | 0.400 | Niterói | Decrescente | 1 | 1.030 | 17.471 |
| SAT N6 | 0.600 | Niterói | Decrescente | 2 | 1.032 | 24.595 |
| SAT N7 | 0.600 | Niterói | Crescente | 1 | 1.025 | 14.868 |
| SAT N8 | 0.600 | Niterói | Decrescente | 1 | 1.030 | 7.161 |
| SAT R1 | 0.669 | Rio de Janeiro | Crescente | 1 | 847 | 6.311 |
| SAT R1 A | 1.020 | Rio de Janeiro | Crescente | 1 | 884 | 26.492 |
| SAT R2 A | 334.385 | Rio de Janeiro | Crescente | 1 | 1.030 | 18.069 |
| SAT R2 B | 333.939 | Rio de Janeiro | Decrescente | 2 | 480 | 33.783 |
| SAT R3 | 0.550 | Rio de Janeiro | Crescente | 1 | 1.032 | 18.287 |
| SAT R4 | 0.800 | Rio de Janeiro | Decrescente | 1 | 957 | 21.949 |
| SAT R4 A | 0.560 | Rio de Janeiro | Decrescente | 1 | 966 | 5.943 |
| SAT R5 A | 0.400 | Rio de Janeiro | Crescente | 1 | 1.032 | 179 |
| SAT R5 B | 0.400 | Rio de Janeiro | Decrescente | 2 | 1.032 | 535 |

</details>
