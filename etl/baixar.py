"""Baixa os arquivos brutos da ANTT listados em data/fontes.json e confere o sha256.
Uso: python etl/baixar.py [--forcar]

A URL de cada arquivo é descoberta pela API CKAN do portal (package_show), procurando
o recurso cujo nome ou URL contém o termo de `procura` (o nome do arquivo). Assim o script
não quebra quando a ANTT troca o caminho, e falha alto se o termo ficar ambíguo, como
aconteceu quando a ANTT publicou o SAT "mensal consolidado" ao lado do horário. Hash diferente do registrado não é erro:
significa que a ANTT publicou uma versão nova, e os números da documentação podem mudar.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FONTES = json.loads((ROOT / "data/fontes.json").read_text(encoding="utf-8"))
UA = {"User-Agent": "ponte-rio-niteroi-etl/1.0"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def url_do_recurso(dataset, termo):
    api = f"{FONTES['portal']}/api/3/action/package_show?id={dataset}"
    with urllib.request.urlopen(urllib.request.Request(api, headers=UA), timeout=60) as r:
        recursos = json.load(r)["result"]["resources"]
    achados = [x for x in recursos if termo in (x.get("name", "") + x.get("url", "")).lower() and x.get("url", "").lower().endswith(".csv")]
    if len(achados) != 1:
        nomes = [x.get("name") for x in achados] or "nenhum"
        raise SystemExit(f"{dataset}: esperava 1 recurso com '{termo}', achei {nomes}. Ajuste 'procura' em data/fontes.json.")
    return achados[0]["url"]


forcar = "--forcar" in sys.argv
for a in FONTES["arquivos"]:
    destino = ROOT / a["destino"]
    if destino.exists() and not forcar:
        print(f"já existe: {a['destino']}")
    else:
        url = url_do_recurso(a["dataset"], a["procura"])
        print(f"baixando {url}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(".parcial")
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, "wb") as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
        tmp.replace(destino)
    h = sha256(destino)
    if h == a["sha256"]:
        print(f"  ok: mesmo arquivo da coleta de {FONTES['coleta']}")
    else:
        print(f"  AVISO: sha256 diferente da coleta de {FONTES['coleta']} (ANTT atualizou o arquivo?).\n"
              f"  esperado {a['sha256']}\n  obtido   {h}\n"
              "  Rode `make docs` e confira se as conclusões ainda passam nos asserts.")
