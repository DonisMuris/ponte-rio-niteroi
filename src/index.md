---
title: Ponte Rio-Niterói
---

<div id="ponte"><div class="estado" role="status">Carregando as ocorrências…</div></div>

```js
import {DuckDBClient} from "npm:@observablehq/duckdb";
import {ponte} from "./components/ponte.js";
```

```js
const meta = FileAttachment("data/meta.json").json();
```

```js
const raiz = document.getElementById("ponte");
DuckDBClient.of({o: FileAttachment("data/ocorrencias.parquet")})
  .then((db) => ponte(db, meta, raiz))
  .catch((e) => {
    console.error(e);
    raiz.innerHTML = '<div class="estado" role="alert"><strong>Não foi possível abrir os dados no navegador.</strong><br>Recarregue a página ou use um navegador com WebAssembly.</div>';
  });
```

## Diferença entre os sentidos, por hora

<p class="selo">Fatia da hora no sentido Niterói menos no sentido Rio. Traço: IC 95% (bootstrap de dias). Fora do zero, não é ruído.</p>

```js
const dif = meta.diferenca_hora;
const fmt = (v) => v.toLocaleString("pt-BR", {minimumFractionDigits: 1, maximumFractionDigits: 1});
display(html`<div class="diferenca" role="img" aria-label="Diferença de participação por hora entre os sentidos, com intervalo de 95%. Os dados estão na tabela abaixo.">${Plot.plot({
  width, height: 300, marginLeft: 52, marginTop: 28,
  x: {type: "band", label: null, tickFormat: (h) => (width < 560 && h % 3 ? "" : `${h}h`), padding: 0.2},
  y: {label: "p.p.", grid: true, tickFormat: fmt},
  color: {domain: ["Niterói", "Rio"], range: ["var(--cat-1)", "var(--cat-2)"]},
  marks: [
    Plot.barY(dif, {x: "hora", y: "dif", fill: (d) => (d.dif > 0 ? "Niterói" : "Rio"), rx: 2}),
    Plot.ruleY([0], {stroke: "var(--axis)"}),
    Plot.ruleX(dif, {x: "hora", y1: "lo", y2: "hi", stroke: "var(--ink)", strokeWidth: 1.5}),
    Plot.text(["↑ mais no sentido Niterói"], {frameAnchor: "top-right", textAnchor: "end", dy: -14, fill: "var(--ink)", fontWeight: 700}),
    Plot.text(["↓ mais no sentido Rio"], {frameAnchor: "bottom-right", textAnchor: "end", dy: -4, fill: "var(--ink)", fontWeight: 700}),
    Plot.tip(dif, Plot.pointerX({x: "hora", y: "dif", title: (d) => `${d.hora}h: ${fmt(d.dif)} p.p.
IC 95%: ${fmt(d.lo)} a ${fmt(d.hi)}`}))
  ]
})}</div>`);
```

<details><summary>Ver como tabela</summary>

```js
display(html`<div class="rolagem" tabindex="0" role="region" aria-label="Diferença por hora"><table><thead><tr><th scope="col">Hora</th><th scope="col">Niterói − Rio (p.p.)</th><th scope="col">IC 95%</th></tr></thead><tbody>${dif.map((d) => html`<tr><th scope="row">${d.hora}h</th><td>${fmt(d.dif)}</td><td>${fmt(d.lo)} a ${fmt(d.hi)}</td></tr>`)}</tbody></table></div>`);
```

</details>

<p class="selo">${meta.etapas.at(-1).n.toLocaleString("pt-BR")} de ${meta.etapas[0].n.toLocaleString("pt-BR")} registros da <a href="https://dados.antt.gov.br/dataset/acidentes-rodovias">ANTT</a> (CC BY), coletados em ${meta.coleta.split("-").reverse().join("/")}. Tratamento e limites: <code>docs/dados.md</code>.</p>
