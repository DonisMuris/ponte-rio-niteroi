"""Normaliza os acidentes da ANTT e o registro curado de interdições. Uso: python etl/build.py"""
import json, re, sys
from pathlib import Path
import duckdb
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
RAW, WEB, TMP = ROOT / "data/raw", ROOT / "src/data", ROOT / "data/tmp"
ACID = RAW / "antt_acidentes/demostrativo_acidentes_ecoponte.csv"
INTER = ROOT / "data/interdicoes.csv"
for d in (WEB, TMP):
    d.mkdir(parents=True, exist_ok=True)

NATUREZA = [  # primeira regra que casar vence
    (r"traseira", "Colisão traseira"),
    (r"^engavetamento", "Engavetamento"),
    (r"^colis.o.*lateral", "Colisão lateral"),
    (r"^queda de (moto|bicicleta|ciclista)", "Queda de moto ou bicicleta"),
    (r"^choque", "Choque com objeto ou veículo parado"),
    (r"^(capotamento|tombamento)", "Capotamento ou tombamento"),
    (r"^atropelamento", "Atropelamento"),
]
SENTIDO = {"Norte": "Niterói", "Decrescente": "Niterói", "Sul": "Rio", "Crescente": "Rio"}


def natureza(tipo):
    t = (tipo or "").strip().lower()
    return next((n for p, n in NATUREZA if re.search(p, t)), "Outros")


def km(v):
    """'327,28', '322.255' e '322+255' -> float"""
    m = re.fullmatch(r"(\d+)(?:[.,+](\d+))?", (v or "").strip())
    if not m:
        return None
    return int(m[1]) + (int(m[2].ljust(3, "0")[:3]) / 1000 if m[2] else 0)


(TMP / "acid.csv").write_text(ACID.read_bytes().decode("cp1252"), encoding="utf-8", newline="")
c = duckdb.connect()
c.create_function("f_natureza", natureza, ["VARCHAR"], "VARCHAR", null_handling="special")
c.create_function("f_km", km, ["VARCHAR"], "DOUBLE", null_handling="special")
c.create_function("f_sentido", lambda s: SENTIDO.get((s or "").strip()), ["VARCHAR"], "VARCHAR", null_handling="special")
c.execute(f"create table bruto as select * from read_csv('{(TMP / 'acid.csv').as_posix()}', delim=';', quote='\"', all_varchar=true)")
c.execute("""create table base as select strptime(data, '%d/%m/%Y')::date as dia, try_cast(left(horario, 2) as int) as hora,
  f_sentido(sentido) as sentido, sentido as sentido_original, f_km(km) as km, trecho, f_natureza(tipo_de_acidente) as natureza,
  tipo_de_acidente, tipo_de_ocorrencia,
  coalesce(try_cast(levemente_feridos as int), 0) + coalesce(try_cast(moderadamente_feridos as int), 0) + coalesce(try_cast(gravemente_feridos as int), 0) as feridos,
  coalesce(try_cast(mortos as int), 0) as mortos from bruto""")

n = lambda s: c.execute(s).fetchone()[0]
etapas = [("CSV da ANTT", n("select count(*) from base"), "")]
# Fora do escopo: registros que não são acidente de trânsito. Não são contados nem exibidos por tipo.
c.execute("create table e1 as select * from base where not (coalesce(tipo_de_ocorrencia, '') ilike 'in21%' or coalesce(tipo_de_acidente, '') ilike 'queda de ponte%')")
etapas.append(("Só acidentes de trânsito", n("select count(*) from e1"), "não é acidente de trânsito"))
c.execute("create table e2 as select * from e1 where sentido is not null")
etapas.append(("Com um sentido definido", n("select count(*) from e2"), "sentido vazio ou “Todos”"))
c.execute("""create table e3 as select * from e2 where km between 321 and 335
  and not regexp_matches(coalesce(trecho, ''), '^(Acesso|N\\d|R\\d|Mergulh|MERGULH)')""")
etapas.append(("Na pista principal (km 321 a 335)", n("select count(*) from e3"), "acessos, ou km ausente ou inválido"))

# Testes: cada um protege uma decisão de normalização
assert n("select count(*) from base where dia is null or hora is null") == 0
assert n("select count(distinct natureza) from base") == 8
# Norte e Decrescente devem ter o mesmo perfil horário; Sul e Crescente também.
perfil = {s: [0] * 24 for s in SENTIDO}
for s, h, k in c.execute("select sentido_original, hora, count(*) from e3 group by 1, 2").fetchall():
    perfil[s][h] = k


def corr(a, b):
    ma, mb = sum(a) / 24, sum(b) / 24
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return num / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5


cor = {f"{a}~{b}": round(corr(perfil[a], perfil[b]), 2) for a in ("Norte", "Sul") for b in ("Crescente", "Decrescente")}
print("correlação horária", cor)
assert cor["Norte~Decrescente"] > cor["Norte~Crescente"] and cor["Sul~Crescente"] > cor["Sul~Decrescente"], "mapeamento de sentido não se sustenta"

c.execute(f"""copy (select row_number() over (order by dia, hora)::int as id, dia::varchar as dia, year(dia)::int as ano, hora::int as hora,
  (isodow(dia) - 1)::int as dsem, sentido, round(km, 2) as km, (km >= 322 and km < 334) as miolo, natureza,
  (feridos + mortos > 0) as vitima, feridos::int as feridos, mortos::int as mortos
  from e3) to '{(WEB / 'ocorrencias.parquet').as_posix()}' (format parquet)""")

# Diferença de participação por hora (Niterói − Rio) com IC 95% por bootstrap de dias (A4 em docs/analises.md).
# O dia é a unidade reamostrada porque acidentes do mesmo dia não são independentes (A7).
RNG, B = np.random.default_rng(20261206), 2000
dias = c.execute("select dia, sentido, hora, count(*) from e3 group by 1, 2, 3").fetchall()
idx = {d: i for i, d in enumerate(sorted({r[0] for r in dias}))}
M = np.zeros((len(idx), 48))
for d, se, h, k in dias:
    M[idx[d], (0 if se == "Niterói" else 24) + h] = k
tot = M.sum(0)
obs = tot[:24] / tot[:24].sum() - tot[24:] / tot[24:].sum()
boot = np.empty((B, 24))
for b in range(B):
    am = M[RNG.integers(0, len(idx), len(idx))].sum(0)
    boot[b] = am[:24] / am[:24].sum() - am[24:] / am[24:].sum()
lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
assert all(lo <= obs) and all(obs <= hi)
diferenca = [{"hora": h, "dif": round(100 * obs[h], 2), "lo": round(100 * lo[h], 2), "hi": round(100 * hi[h], 2)} for h in range(24)]

cur = c.execute(f"select * from read_csv('{INTER.as_posix()}', all_varchar=true) where confianca = 'conferida' order by inicio")
cols = [d[0] for d in cur.description]
inter = [dict(zip(cols, r)) for r in cur.fetchall()]
meta = {"coleta": "2026-11-29", "ate": n("select max(dia)::varchar from base"), "etapas": [{"nome": a, "n": b, "motivo": m} for a, b, m in etapas],
        "tipos_originais": n("select count(distinct tipo_de_acidente) from base"), "correlacao": cor, "interdicoes": inter,
        "bootstrap": {"replicas": B, "dias": len(idx)}, "diferenca_hora": diferenca}
(WEB / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(meta["etapas"], ensure_ascii=False, indent=1))
for r in c.execute("select natureza, count(*), list(distinct tipo_de_acidente) filter (where natureza = 'Outros') from e3 group by 1 order by 2 desc").fetchall(): print(r)
for r in c.execute("select sentido, mode(hora), count(*), sum((feridos + mortos > 0)::int) from e3 group by 1").fetchall(): print(r)
print(c.execute("select sentido, list(k order by hora) from (select sentido, hora, count(*) k from e3 group by 1, 2) group by 1").fetchall())
print("vítima por ano", c.execute("select year(dia), sum((feridos + mortos > 0)::int), count(*) from e3 group by 1 order by 1").fetchall())
print("tipo x vítima", c.execute("select tipo_de_ocorrencia, sum((feridos+mortos>0)::int), count(*) from e3 group by 1").fetchall())
