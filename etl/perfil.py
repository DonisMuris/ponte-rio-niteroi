"""Gera docs/dados.md (fontes e tratamento) e docs/analises.md (testes que sustentam cada gráfico).
Uso: python etl/perfil.py (depois de etl/build.py)

Os números dos dois documentos saem do dado. Cada conclusão escrita tem um assert:
se um dado novo da ANTT deixar de sustentá-la, o script falha em vez de publicar texto falso.
"""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy import stats

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ACID = ROOT / "data/tmp/acid.csv"  # cópia UTF-8 escrita por build.py
SAT = ROOT / "data/raw/antt_sat/volume-sat-ecoponte.csv"
OCOR = ROOT / "src/data/ocorrencias.parquet"
META = json.loads((ROOT / "src/data/meta.json").read_text(encoding="utf-8"))
FONTES = json.loads((ROOT / "data/fontes.json").read_text(encoding="utf-8"))

c = duckdb.connect()
c.execute(f"create table acid as select * from read_csv('{ACID.as_posix()}', delim=';', quote='\"', all_varchar=true)")
c.execute(f"create table sat as select * from read_csv('{SAT.as_posix()}', delim=';', quote='\"', all_varchar=true, encoding='latin-1')")
c.execute(f"create table o as select * from '{OCOR.as_posix()}'")
c.execute(f"create table inter as select * from read_csv('{(ROOT / 'data/interdicoes.csv').as_posix()}', all_varchar=true)")
q = lambda s: c.execute(s).fetchall()
one = lambda s: c.execute(s).fetchone()[0]
nf = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
pct = lambda x, d=1: f"{nf(100 * x, d)}%"
pv = lambda p: "< 0,001" if p < 0.001 else nf(p, 3)
dm = lambda d: f"{d:%m/%Y}"


class Doc(list):
    def tabela(self, cab, linhas):
        self.append("| " + " | ".join(cab) + " |")
        self.append("|" + "---|" * len(cab))
        for l in linhas:
            self.append("| " + " | ".join(str(x) for x in l) + " |")
        self.append("")

    def p(self, *linhas):
        self.extend(linhas)
        self.append("")


def cramer(t):
    chi2, p, dof, _ = stats.chi2_contingency(t)
    return chi2, p, dof, (chi2 / (t.sum() * (min(t.shape) - 1))) ** 0.5


def wilson(k, n, z=1.96):
    p = k / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    meia = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return centro - meia, centro + meia


TIPO_ACID = {
    "data": "temporal (dia)", "horario": "temporal cíclica (hora)", "n_da_ocorrencia": "identificador",
    "tipo_de_ocorrencia": "nominal", "km": "quantitativa contínua (posição linear)", "trecho": "nominal",
    "sentido": "nominal", "tipo_de_acidente": "nominal, alta cardinalidade", "tipo_de_pista": "nominal",
}
for v in ("automovel", "bicicleta", "caminhao", "moto", "onibus", "outros", "tracao_animal",
          "transporte_de_cargas_especiais", "trator_maquinas", "utilitarios"):
    TIPO_ACID[v] = "discreta (veículos)"
for v in ("ilesos", "levemente_feridos", "moderadamente_feridos", "gravemente_feridos", "mortos"):
    TIPO_ACID[v] = "discreta (pessoas)"
TIPO_SAT = {
    "concessionaria": "nominal", "identificador": "nominal (sensor)", "rodovia": "nominal (nome do acesso)",
    "uf": "nominal", "km_m": "quantitativa contínua", "municipio": "nominal", "tipo_de_pista": "nominal",
    "latitude": "espacial", "longitude": "espacial", "data_de_passagem": "temporal (dia)",
    "sentido_da_passagem": "nominal", "faixa_da_passagem": "ordinal (faixa da pista)",
    "faixa_de_velocidade": "ordinal (8 classes)", "tipo_de_veiculo": "nominal", "volume_total": "discreta (contagem agregada)",
}


def perfil(tab, tipos):
    cols = [r[0] for r in q(f"describe {tab}")]
    assert set(cols) == set(tipos), f"colunas mudaram em {tab}: {set(cols) ^ set(tipos)}"
    n = one(f"select count(*) from {tab}")
    linhas = []
    for col in cols:
        dist, vaz = q(f"select count(distinct {col}), count(*) filter (where nullif(trim({col}), '') is null) from {tab}")[0]
        if tipos[col].startswith(("discreta", "quantitativa")):
            mn, mx = q(f"select min(try_cast(replace({col}, ',', '.') as double)), max(try_cast(replace({col}, ',', '.') as double)) from {tab}")[0]
            ex = f"{nf(mn, 2 if mn % 1 else 0)} a {nf(mx, 2 if mx % 1 else 0)}" if mn is not None else "—"
        elif dist <= 8:
            ex = ", ".join(f"{v if v is not None else '(vazio)'} ({nf(k)})" for v, k in q(f"select {col}, count(*) from {tab} group by 1 order by 2 desc, 1"))
        else:
            ex = ", ".join(f"`{v}`" for (v,) in q(f"select {col} from {tab} where nullif(trim({col}), '') is not null group by 1 order by count(*) desc, 1 limit 3"))
        linhas.append([f"`{col}`", tipos[col], nf(dist), (pct(vaz / n) if vaz / n >= 0.001 else f"{vaz} linha(s)") if vaz else "0", ex.replace("|", "/")])
    return n, linhas


# ====================================================================== números
n_acid, perfil_acid = perfil("acid", TIPO_ACID)
n_sat, perfil_sat = perfil("sat", TIPO_SAT)
a0, a1 = q("select min(strptime(data, '%d/%m/%Y')), max(strptime(data, '%d/%m/%Y')) from acid")[0]
s0, s1 = q("select min(strptime(data_de_passagem, '%d/%m/%Y')), max(strptime(data_de_passagem, '%d/%m/%Y')) from sat")[0]
sens = q("""select identificador, km_m, municipio, string_agg(distinct sentido_da_passagem, '/'), string_agg(distinct faixa_da_passagem, ','),
  count(distinct data_de_passagem), round(sum(volume_total::bigint) / count(distinct data_de_passagem)) from sat group by 1, 2, 3 order by 1""")
principal = [s for s in sens if float(s[1]) > 300]
assert all("," not in s[4] for s in sens), "algum sensor passou a medir mais de uma faixa"
inter = q("select inicio, fim, sentido, motivo, fonte_url, nota from inter where confianca = 'conferida' order by inicio")
sentidos = dict(q("select coalesce(sentido, '(vazio)'), count(*) from acid group by 1 order by 2 desc"))
tipos_oc = one("select count(distinct tipo_de_ocorrencia) from acid")
etapas = META["etapas"]
cor = META["correlacao"]
arq = {Path(a["destino"]).name: a for a in FONTES["arquivos"]}

anos = q("select ano, count(*), sum(vitima::int) from o group by 1 order by 1")
salto = {a: k - vi for a, k, vi in anos}
assert salto[2017] > 2.5 * salto[2016] and salto[2018] > 2.5 * salto[2019], "o salto de 2017-2018 sumiu"
km_int_antes = one("select avg((km = floor(km))::int) from o where ano <= 2020")
km_int_depois = one("select avg((km = floor(km))::int) from o where ano >= 2021")
assert km_int_antes > 0.3 and km_int_depois < 0.1, "a mudança de precisão do km não se sustenta"
pontas_antes = one("select avg((not miolo)::int) from o where ano <= 2020")
pontas_depois = one("select avg((not miolo)::int) from o where ano >= 2021")
assert pontas_antes > 0.1 and pontas_depois < 0.01, "a mudança de escopo nas pontas não se sustenta"
acessos = q(r"""select year(strptime(data, '%d/%m/%Y')) a, count(*) from acid
  where regexp_matches(coalesce(trecho, ''), '^(Acesso|N\d|R\d|Mergulh|MERGULH)') group by 1 order by 1""")

# ====================================================================== dados.md
D = Doc()
D.p("# Dados: fontes e tratamento",
    "> Gerado por `etl/perfil.py` a partir do dado. Não edite à mão: rode `make docs`.")

D.p("## Fontes")
D.tabela(["Fonte", "O que é uma linha", "Período", "Tamanho", "Uso no projeto"], [
    [f"[ANTT · Acidentes Ecoponte]({arq['demostrativo_acidentes_ecoponte.csv']['pagina']})", "uma ocorrência registrada pela concessionária",
     f"{dm(a0)} a {dm(a1)}", f"{nf(n_acid)} linhas, CSV cp1252", "base do dashboard"],
    [f"[ANTT · Contadores SAT]({arq['volume-sat-ecoponte.csv']['pagina']})", "volume de um dia, por sensor, sentido e faixa de velocidade",
     f"{dm(s0)} a {dm(s1)}", f"{nf(n_sat)} linhas, {len(sens)} sensores", "Só perfil: não mede o tabuleiro ([A9](analises.md#a9))"],
    ["Notícias · Interdições", "um evento conferido na matéria de origem", "2021 a 2026", f"{len(inter)} eventos", "Amostra curada, nunca total"],
])
dd, mm, aa = FONTES["coleta"].split("-")[::-1]
D.p(f"Licença CC BY. Coleta em {dd}/{mm}/{aa}; tamanho e sha256 de cada arquivo em [`data/fontes.json`](../data/fontes.json). "
    "`make baixar` descobre a URL pela API do portal e avisa se a ANTT trocou o arquivo.")

D.p("## Do CSV ao gráfico")
fluxo = ["flowchart LR"]
for i, e in enumerate(etapas):
    fluxo.append(f'  E{i}["{e["nome"]}<br/><b>{nf(e["n"])}</b>"]')
for i in range(1, len(etapas)):
    fluxo.append(f'  E{i - 1} -- "−{nf(etapas[i - 1]["n"] - etapas[i]["n"])}: {etapas[i]["motivo"]}" --> E{i}')
fluxo.append(f'  E{len(etapas) - 1} --> P[("ocorrencias.parquet")]')
D.p("```mermaid", *fluxo, "```")
D.p(f"{nf(etapas[-1]['n'])} ocorrências ({pct(etapas[-1]['n'] / etapas[0]['n'], 0)} do CSV) chegam ao dashboard. "
    "Fica fora o que não é acidente de trânsito, o que não tem sentido definido e o que está nas alças de acesso.")

D.p("## Problemas e tratamento")
D.tabela(["Problema", "Evidência no dado", "Tratamento", "Como é conferido"], [
    ["API da ANTT incompleta", "devolve 3.500 linhas e troca dia e mês", "ler o CSV completo, data em `dd/mm/aaaa`", "`assert` sem data ou hora nula"],
    ["Codificação", "CSV em cp1252", "conversão explícita para UTF-8", "—"],
    ["Sentido em dois vocabulários", ", ".join(f"{k} ({nf(v)})" for k, v in sentidos.items()),
     "Norte e Decrescente = Niterói; Sul e Crescente = Rio",
     f"perfil horário: r = {nf(cor['Norte~Decrescente'], 2)} e {nf(cor['Sul~Crescente'], 2)}; pares trocados, {nf(cor['Norte~Crescente'], 2)} e {nf(cor['Sul~Decrescente'], 2)}"],
    ["Tipo de acidente", f"{META['tipos_originais']} grafias (`Colisão - Traseira`, `Colisão traseira`…)", "8 naturezas por regras versionadas", "`assert` de 8 classes"],
    ["Rótulo de vítima", f"{tipos_oc} grafias (`com vítima`, `Com vítima`, `ac02`…)", "vítima = feridos + mortos > 0", "coincide com os rótulos legíveis"],
    ["Formato do km", "`327,28`, `322.255`, `322+255`", "um parser para os três", "km fora de 321–335 sai na linhagem"],
])

D.p("## Três mudanças de registro",
    "A série anual lida sem cuidado erra em três pontos. Cada um vira uma regra no dashboard.")
D.tabela(["Quando", "O que mudou", "Evidência", "Como o dashboard lida"], [
    ["2017–2018", "registro de acidentes sem vítima infla", f"sem vítima: {nf(salto[2016])} em 2016; {nf(salto[2017])} e {nf(salto[2018])}; {nf(salto[2019])} em 2019", "vista por ano destaca com vítima ([A1](analises.md#a1))"],
    ["até 2020", "km anotado como inteiro", f"{pct(km_int_antes, 0)} com km inteiro, contra {pct(km_int_depois, 0)} depois", "1 km por coluna se o período inclui esses anos ([A2](analises.md#a2))"],
    ["2021", "cabeceiras passam a ser registradas como acesso", f"pontas: {pct(pontas_antes, 0)} → {pct(pontas_depois, 1)}, enquanto surgem registros de acesso", "anos comparados só no km 322–334 ([A2b](analises.md#a2b))"],
])

D.p("## O que o dado não sustenta",
    "- Taxa ou risco: não há volume de tráfego do tabuleiro, só contagem de registros ([A9](analises.md#a9)).",
    "- Duração de interdição e atraso: o CSV não tem hora de liberação, e o SAT é diário e fica nas alças.",
    "- Causa: o estudo descreve padrões de registro, não explica por que os acidentes acontecem.")

D.p("## Interdições noticiadas",
    "Não há base aberta de interdições. A lista traz só eventos conferidos na matéria de origem.")
D.tabela(["Início", "Sentido", "Motivo", "Até a liberação", "Fonte"],
         [[i[0].replace("T", " "), i[2], i[3], f"{round((np.datetime64(i[1]) - np.datetime64(i[0])) / np.timedelta64(1, 'm'))} min", f"[matéria]({i[4]})"] for i in inter])

D.p("## Perfil das colunas", "<details><summary>Acidentes (ANTT): tipo, cardinalidade e vazios</summary>", "")
D.tabela(["Coluna", "Tipo", "Distintos", "Vazios", "Faixa ou valores mais comuns"], perfil_acid)
D.p("</details>", "", "<details><summary>Contadores SAT (ANTT): colunas e sensores</summary>", "")
D.tabela(["Coluna", "Tipo", "Distintos", "Vazios", "Faixa ou valores mais comuns"], perfil_sat)
D.p(f"{len(sens)} sensores: {len(sens) - len(principal)} em alças (km abaixo de 2) e {len(principal)} na rodovia ({', '.join(s[0] for s in principal)}). Todos medem uma única faixa.")
D.tabela(["Sensor", "km", "Município", "Sentido", "Faixa", "Dias com dado", "Veículos/dia"],
         [[s[0], s[1], s[2], s[3], s[4], nf(s[5]), nf(s[6])] for s in sens])
D.p("</details>")

# ====================================================================== analises.md
resumo = []  # (id, pergunta, resultado, no dashboard)
corpo = Doc()


def secao(ident, titulo):
    corpo.p(f'<a id="{ident.lower()}"></a>', "", f"## {ident}. {titulo}")


secao("A1", "A série anual é comparável?")
t = np.array([[k - v, v] for _, k, v in anos])
chi2, p, dof, v = cramer(t)
corpo.tabela(["Ano", "Total", "Com vítima", "Sem vítima", "% com vítima"], [[a, nf(k), nf(vi), nf(k - vi), pct(vi / k, 0)] for a, k, vi in anos])
corpo.p(f"χ² de homogeneidade (vítima × ano): χ² = {nf(chi2, 1)}, gl = {dof}, p {pv(p)}, V = {nf(v, 2)}. "
        "O sem vítima salta em 2017–18 sem salto equivalente no com vítima: mudança de critério, não de risco.")
resumo.append(("A1", "A série anual é comparável?", "Não pelo total: o sem vítima infla em 2017–18", "Vista por ano destaca com vítima"))

secao("A2", "Qual resolução o km suporta?")
prec = q("select ano, avg((km = floor(km))::int) from o group by 1 order by 1")
corpo.tabela(["Ano"] + [str(a) for a, _ in prec], [["km inteiro"] + [pct(x, 0) for _, x in prec]])
corpo.p(f"Até 2020, {pct(km_int_antes, 0)} dos registros têm km inteiro; depois, {pct(km_int_depois, 0)}. Em faixas de 0,5 km, o km inteiro cria picos falsos.")
resumo.append(("A2", "Qual resolução o km suporta?", "1 km até 2020; 0,5 km depois", "Vista por km troca a largura da coluna"))

secao("A2b", "O trecho coberto é o mesmo todo ano?")
ext = q("select ano, min(km), max(km), count(*) filter (where not miolo), count(*) filter (where miolo) from o group by 1 order by 1")
corpo.tabela(["Ano", "km mín.", "km máx.", "Nas pontas", "No miolo (322–334)"], [[a, nf(mn, 2), nf(mx, 2), nf(pt), nf(mi)] for a, mn, mx, pt, mi in ext])
corpo.p(f"As pontas caem de {pct(pontas_antes, 0)} para {pct(pontas_depois, 1)} em 2021, quando surgem os registros de acesso "
        f"({', '.join(f'{a}: {nf(k)}' for a, k in acessos)}). As cabeceiras mudaram de rótulo; não deixaram de ter acidentes.")
resumo.append(("A2b", "O trecho coberto é o mesmo?", "Não: em 2021 as cabeceiras viram acesso", "Anos comparados só no km 322–334"))

secao("A3", "Existe trecho crítico?")
kms = q("select floor(km)::int k, count(*), count(*) filter (where sentido = 'Niterói'), count(*) filter (where sentido = 'Rio') from o where ano >= 2021 and miolo group by 1 order by 1")
obs = np.array([k for _, k, _, _ in kms])
chi2, p = stats.chisquare(obs)
topo = max(kms, key=lambda r: r[1])
mediana = float(np.median(obs))
assert topo[0] == 322 and topo[1] > 2 * mediana, "o km 322 deixou de ser o trecho crítico"
corpo.tabela(["km"] + [str(k) for k, *_ in kms], [["Total"] + [nf(x) for _, x, _, _ in kms], ["Niterói"] + [nf(x) for *_, x, _ in kms], ["Rio"] + [nf(x) for *_, x in kms]])
corpo.p(f"2021 em diante, miolo comum. Contra distribuição uniforme: χ² = {nf(chi2, 1)}, gl = {len(obs) - 1}, p {pv(p)}. "
        f"O km {topo[0]} tem {pct(topo[1] / obs.sum(), 0)} das ocorrências, {nf(topo[1] / mediana, 1)} vezes a mediana por km, nos dois sentidos.")
resumo.append(("A3", "Existe trecho crítico?", f"km 322: {nf(topo[1] / mediana, 1)}× a mediana", "Vista por km"))

secao("A4", "Os dois sentidos têm o mesmo perfil horário?")
hs = np.zeros((2, 24), int)
for s, h, k in q("select sentido, hora, count(*) from o group by 1, 2"):
    hs[0 if s == "Niterói" else 1, h] = k
chi2, p, dof, v = cramer(hs)
B = META["bootstrap"]["replicas"]
lo = np.array([d["lo"] for d in META["diferenca_hora"]]) / 100
hi = np.array([d["hi"] for d in META["diferenca_hora"]]) / 100
obs_d = hs[0] / hs[0].sum() - hs[1] / hs[1].sum()
assert np.allclose(100 * obs_d, [d["dif"] for d in META["diferenca_hora"]], atol=0.01), "meta.json desatualizado: rode build.py"
pico_n, pico_r = int(hs[0].argmax()), int(hs[1].argmax())
manha = [h for h in range(24) if hi[h] < 0]
tarde = [h for h in range(24) if lo[h] > 0]
assert pico_r in range(6, 10) and pico_n in range(15, 20), "os picos por sentido mudaram"
corpo.p(f"χ² de independência (hora × sentido): χ² = {nf(chi2, 1)}, gl = {dof}, p {pv(p)}, V = {nf(v, 2)}. Pico no sentido Rio às {pico_r}h e no sentido Niterói às {pico_n}h.",
        "",
        f"Diferença de participação por hora (Niterói − Rio), com IC 95% por bootstrap de dias ({nf(B)} réplicas, calculado em `build.py`). "
        "O dia é a unidade reamostrada porque acidentes do mesmo dia não são independentes ([A7](#a7)). "
        f"Intervalo fora do zero: sentido Rio às {', '.join(f'{h}h' for h in manha)}; sentido Niterói às {', '.join(f'{h}h' for h in tarde)}.")
corpo.p("<details><summary>Diferença e intervalo por hora</summary>", "")
corpo.tabela(["Hora", "Diferença (p.p.)", "IC 95%"], [[f"{h}h", nf(100 * obs_d[h], 1), f"{nf(100 * lo[h], 1)} a {nf(100 * hi[h], 1)}"] for h in range(24)])
corpo.p("</details>")
resumo.append(("A4", "Os sentidos têm o mesmo horário?", f"Não: pico às {pico_r}h (Rio) e às {pico_n}h (Niterói), fora do ruído", "Vista por hora e gráfico da diferença"))

secao("A5", "O dia da semana importa?")
dmin, dmax = q("select min(dia::date), max(dia::date) from o")[0]
cal = np.zeros(7)
for i in range((dmax - dmin).days + 1):
    cal[(dmin.toordinal() + i - 1) % 7] += 1  # toordinal 1 = segunda
ds = np.zeros(7)
for d, k in q("select dsem, count(*) from o group by 1"):
    ds[d] = k
chi2, p = stats.chisquare(ds, cal / cal.sum() * ds.sum())
media_dia = ds / cal
assert media_dia.argmax() == 4 and media_dia.argmin() == 6, "sexta e domingo deixaram de ser os extremos"
corpo.tabela(["", "seg", "ter", "qua", "qui", "sex", "sáb", "dom"], [["Acidentes por dia do calendário"] + [nf(x, 2) for x in media_dia]])
corpo.p(f"Contra o esperado pelo calendário: χ² = {nf(chi2, 1)}, gl = 6, p {pv(p)}. Sexta tem {pct(media_dia[4] / media_dia[6] - 1, 0)} a mais por dia que domingo.")
resumo.append(("A5", "O dia da semana importa?", f"Sim: sexta {pct(media_dia[4] / media_dia[6] - 1, 0)} acima de domingo", "Vista hora × dia"))

secao("A6", "Que natureza fere mais?")
nat = q("select natureza, count(*), sum(vitima::int), sum(mortos) from o group by 1 order by 2 desc")
linhas = []
for nome, k, vi, m in nat:
    a, b = wilson(vi, k)
    linhas.append([nome, nf(k), pct(vi / k, 0), f"{pct(a, 0)} a {pct(b, 0)}", nf(m)])
corpo.tabela(["Natureza", "Ocorrências", "% com vítima", "IC 95% (Wilson)", "Mortos"], linhas)
g = {nome: vi / k for nome, k, vi, _ in nat}
assert g["Atropelamento"] > 0.8 and g["Queda de moto ou bicicleta"] > 0.7 and g["Colisão traseira"] < 0.5
corpo.p("Volume e gravidade apontam para lados opostos: a colisão traseira é a mais frequente e das menos graves; atropelamento e queda de moto são raros e quase sempre ferem.")
resumo.append(("A6", "Que natureza fere mais?", "As raras: atropelamento e queda de moto", "Vista por natureza, com % e IC"))

secao("A7", "Os dias são independentes?")
dias_cal = (dmax - dmin).days + 1
por_dia = np.zeros(dias_cal)
for d, k in q("select dia::date, count(*) from o group by 1"):
    por_dia[(d - dmin).days] = k
m, s2 = por_dia.mean(), por_dia.var(ddof=1)
assert s2 / m > 1.1, "a sobredispersão sumiu"
corpo.p(f"Média de {nf(m, 2)} acidentes por dia, variância de {nf(s2, 2)}: índice de dispersão {nf(s2 / m, 2)} (Poisson = 1). "
        "Os acidentes se agrupam em dias ruins; um intervalo que supõe Poisson ficaria estreito demais, por isso A4 reamostra dias.")
resumo.append(("A7", "Os dias são independentes?", f"Não: dispersão {nf(s2 / m, 2)}", "Justifica o bootstrap de A4"))

secao("A8", "Há tendência recente?")
anual = q("select ano, sum(vitima::int) from o where ano between 2019 and 2025 and miolo group by 1 order by 1")
tau, p = stats.kendalltau([a for a, _ in anual], [v for _, v in anual])
corpo.p(f"Com vítima no miolo comum, 2019 a 2025: {', '.join(f'{a}: {nf(v)}' for a, v in anual)}. τ de Kendall = {nf(tau, 2)}, p = {pv(p)}. "
        "Sem volume de tráfego anual, não dá para separar mais risco de mais tráfego ou de registro mais completo.")
resumo.append(("A8", "Há tendência?", f"A contagem sobe (τ = {nf(tau, 2)}), mas sem exposição", "Sem linha de tendência nem taxa"))

secao("A9", "Dá para calcular taxa por veículo?")
corpo.p(f"Não. Só {len(principal)} dos {len(sens)} sensores SAT ficam na rodovia, cada um mede uma faixa, e nenhum cobre os acidentes antes de 2024. "
        "Um índice de lentidão nos acessos foi testado e descartado: o contador diário não enxerga uma interdição de 30 minutos.")
resumo.append(("A9", "Dá para calcular taxa?", "Não: o SAT não mede o tabuleiro", "Nenhum gráfico usa taxa ou risco"))

A = Doc()
A.p("# Análises",
    "> Gerado por `etl/perfil.py`. Cada análise testa se o dado aguenta um gráfico antes de desenhá-lo; um `assert` derruba o build se a conclusão deixar de valer.")
A.tabela(["#", "Pergunta", "Resultado", "No dashboard"], [[f"[{i}](#{i.lower()})", pq, r, d] for i, pq, r, d in resumo])
A.extend(corpo)

(ROOT / "docs/dados.md").write_text("\n".join(D), encoding="utf-8")
(ROOT / "docs/analises.md").write_text("\n".join(A), encoding="utf-8")
print(f"escrito docs/dados.md ({len(D)} linhas) e docs/analises.md ({len(A)} linhas)")
