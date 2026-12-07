import {html} from "npm:htl";

const VISTAS = {km: "Onde (km)", hora: "Hora do dia", semana: "Hora × dia", natureza: "Natureza", ano: "Ano"};
const DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"];
const MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
const SENTIDOS = ["Niterói", "Rio"];
const PADRAO = {vista: "hora", sentido: "", natureza: "", vitima: "", de: "2015", ate: "2026", km0: "321", km1: "335"};
const nf = new Intl.NumberFormat("pt-BR");
const reduz = matchMedia("(prefers-reduced-motion: reduce)");
const escuro = matchMedia("(prefers-color-scheme: dark)");
const pc = (x) => `${nf.format(Math.round(100 * x))}%`;
// Intervalo de Wilson para proporção (o mesmo de etl/perfil.py, A6).
const wilson = (k, n, z = 1.96) => {
  const p = k / n, d = 1 + (z * z) / n, c = (p + (z * z) / (2 * n)) / d;
  const m = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, c - m), Math.min(1, c + m)];
};

export function titulo(linhas) {
  const pico = (s) => {
    const h = Array(24).fill(0);
    for (const d of linhas) if (d.sentido === s) h[d.hora]++;
    return h.indexOf(Math.max(...h));
  };
  const [n, r] = SENTIDOS.map(pico);
  return n === r
    ? `Nos dois sentidos, os acidentes na Ponte se concentram às ${r}h`
    : `Os acidentes na Ponte têm dois picos: ${r}h no sentido Rio e ${n}h no sentido Niterói`;
}

export async function ponte(db, meta, raiz) {
  const linhas = Array.from(await db.query("select id, dia, ano, hora, dsem, sentido, km, natureza, vitima, feridos, mortos from o order by id"), (d) => ({
    id: Number(d.id), dia: d.dia, ano: Number(d.ano), hora: Number(d.hora), dsem: Number(d.dsem), sentido: d.sentido, km: Number(d.km),
    natureza: d.natureza, vitima: d.vitima, feridos: Number(d.feridos), mortos: Number(d.mortos), x: 0, y: 0, a: 0
  }));
  const anos = [...new Set(linhas.map((d) => d.ano))].sort();
  const conta = new Map();
  for (const d of linhas) conta.set(d.natureza, (conta.get(d.natureza) ?? 0) + 1);
  const naturezas = [...conta.keys()].sort((a, b) => (a === "Outros") - (b === "Outros") || conta.get(b) - conta.get(a));
  const kms = Array.from({length: 15}, (_, i) => 321 + i);
  const validos = {
    vista: Object.keys(VISTAS), sentido: ["", ...SENTIDOS], natureza: ["", ...naturezas], vitima: ["", "1"],
    de: anos.map(String), ate: anos.map(String), km0: kms.map(String), km1: kms.map(String)
  };
  const s = {...PADRAO};
  const u = new URLSearchParams(location.search);
  for (const k in s) if (validos[k].includes(u.get(k))) s[k] = u.get(k);

  // Controles
  const opt = (v, t, k) => html`<option value=${v} selected=${s[k] === v}>${t}</option>`;
  const sel = {
    sentido: html`<select>${opt("", "Ambos", "sentido")}${SENTIDOS.map((v) => opt(v, v, "sentido"))}</select>`,
    natureza: html`<select>${opt("", "Todas", "natureza")}${naturezas.map((v) => opt(v, v, "natureza"))}</select>`,
    vitima: html`<select>${opt("", "Todas", "vitima")}${opt("1", "Só com vítima", "vitima")}</select>`,
    de: html`<select>${anos.map((v) => opt(String(v), v, "de"))}</select>`,
    ate: html`<select>${anos.map((v) => opt(String(v), v, "ate"))}</select>`,
    km0: html`<select>${kms.map((v) => opt(String(v), v, "km0"))}</select>`,
    km1: html`<select>${kms.map((v) => opt(String(v), v, "km1"))}</select>`
  };
  const reset = html`<button type="button">Limpar filtros</button>`;
  const radios = Object.entries(VISTAS).map(([v, t]) => {
    const i = html`<input type="radio" name="vista" value=${v} checked=${s.vista === v}>`;
    i.onchange = () => { s.vista = v; atualizar(); };
    return html`<label>${i}<span>${t}</span></label>`;
  });
  const estreito = matchMedia("(max-width: 560px)").matches;
  const form = html`<form class="filtros" aria-label="Filtros">
    <label>Sentido ${sel.sentido}</label><label>Natureza ${sel.natureza}</label><label>Ocorrências ${sel.vitima}</label>
    <label>De ${sel.de}</label><label>Até ${sel.ate}</label><label>km inicial ${sel.km0}</label><label>km final ${sel.km1}</label>${reset}</form>`;
  form.onsubmit = (e) => e.preventDefault();
  // no mobile os sete filtros ficam recolhidos; o resumo diz quantos estão ativos.
  const rotFiltros = html`<summary></summary>`;
  const caixa = html`<details class="caixa-filtros" open=${!estreito}>${rotFiltros}${form}</details>`;

  const canvas = html`<canvas role="img"></canvas>`;
  const dica = html`<div class="dica" hidden></div>`;
  const marca = html`<div class="selecao" hidden></div>`;
  const palco = html`<div class="palco">${canvas}${marca}${dica}</div>`;
  const resumo = html`<p class="resumo" aria-live="polite"></p>`;
  const nota = html`<p class="selo"></p>`;
  const kpis = html`<dl class="kpis"></dl>`;
  const tAgg = html`<div class="rolagem" tabindex="0" role="region" aria-label="Tabela da vista atual"></div>`;
  const tReg = html`<div class="rolagem" tabindex="0" role="region" aria-label="Últimas ocorrências do filtro"></div>`;

  raiz.replaceChildren(
    html`<h1>${titulo(linhas)}</h1>`,
    html`<p class="selo">Acidentes na pista principal, jun/2015 a ${meta.ate.slice(5, 7)}/${meta.ate.slice(0, 4)} · ANTT/Ecoponte · cada ponto é uma ocorrência</p>`,
    caixa,
    html`<fieldset class="vistas"><legend>Organizar os pontos por</legend>${radios}</fieldset>`,
    resumo,
    palco,
    nota,
    kpis,
    html`<details><summary>Ver a vista como tabela</summary>${tAgg}</details>`,
    html`<details><summary>Ver as 100 ocorrências mais recentes do filtro</summary>${tReg}</details>`
  );

  // Canvas
  let W = 0, H = 0, cor = {}, eixos = [], marcas = [], regua = null, icNat = new Map(), quadro = 0;
  const ctx = canvas.getContext("2d");
  const lerCor = () => {
    const cs = getComputedStyle(document.documentElement);
    const v = (k) => cs.getPropertyValue(k).trim();
    cor = {"Niterói": v("--cat-1"), Rio: v("--cat-2"), tinta: v("--ink"), tinta2: v("--ink-2"), eixo: v("--axis"), linha: v("--line"), fundo: v("--bg")};
  };
  // A2: até 2020 o km vinha quase sempre inteiro; meio quilômetro só com período a partir de 2021.
  const passoKm = () => (+s.de <= 2020 ? 1 : 0.5);
  const chave = (d) => {
    if (s.vista === "km") { const pk = passoKm(); return Math.min(Math.floor(d.km / pk) * pk, 335 - pk); }
    return s.vista === "semana" ? d.dsem * 24 + d.hora : d[s.vista];
  };
  const fraco = (d) => s.vista === "ano" && !d.vitima; // na vista por ano o destaque é "com vítima"

  // Células: cada uma empilha pontos a partir de uma base, num sentido.
  function layout(vis) {
    const est = W < 560;
    eixos = []; marcas = []; regua = null;
    const porSentido = s.vista !== "semana";
    const grupos = new Map();
    for (const d of vis) {
      const k = porSentido ? `${chave(d)}|${d.sentido}` : `${chave(d)}`;
      if (!grupos.has(k)) grupos.set(k, []);
      grupos.get(k).push(d);
    }
    // Com vítima junto ao eixo; na matriz, Niterói embaixo e Rio em cima em cada célula.
    if (s.vista === "ano") for (const g of grupos.values()) g.sort((a, b) => b.vitima - a.vitima);
    if (s.vista === "semana") for (const g of grupos.values()) g.sort((a, b) => (a.sentido === "Rio") - (b.sentido === "Rio"));
    const legenda = (y) => eixos.push({t: "● Niterói", x: 8, y, al: "left", c: cor["Niterói"]}, {t: "● Rio", x: 100, y, al: "left", c: cor.Rio});
    const cels = [];
    if (s.vista === "natureza") {
      // A6: ao lado da contagem, a parcela com vítima e o IC de Wilson, numa régua de 0 a 100%.
      const ic = !est && !s.vitima ? 190 : 0;
      const esq = est ? 8 : 250, topo = 26, alt = (H - topo - (ic ? 24 : 8)) / naturezas.length;
      const r0 = W - ic + 24, r1 = W - 16, rx = (p) => r0 + p * (r1 - r0);
      if (ic) {
        for (const p of [0, 0.5, 1]) {
          marcas.push({k: "seg", x0: rx(p), y0: topo, x1: rx(p), y1: H - 22, c: cor.linha, lw: 1});
          eixos.push({t: pc(p), x: rx(p), y: H - 12, al: p ? (p < 1 ? "center" : "right") : "left", s: 11});
        }
        eixos.push({t: "% com vítima (IC 95%)", x: r0, y: 12, al: "left", f: 1});
      }
      naturezas.forEach((n, i) => {
        const r = icNat.get(n), duas = est && r && !s.vitima;
        const y = topo + i * alt, tira = duas ? 32 : est ? 20 : 4;
        eixos.push({t: n, x: est ? esq : esq - 12, y: est ? y + 12 : y + alt / 2, al: est ? "left" : "right"});
        if (duas) eixos.push({t: `${pc(r.p)} com vítima (IC ${pc(r.lo)} a ${pc(r.hi)})`, x: esq, y: y + 25, al: "left", s: 11});
        SENTIDOS.forEach((se, j) => {
          const meia = (alt - tira - 6) / 2;
          cels.push({g: grupos.get(`${n}|${se}`) ?? [], modo: "linha", x: esq, y: y + tira + j * (meia + 2), larg: W - esq - 8 - ic, esp: meia});
        });
        if (ic && r) {
          const ym = y + alt / 2;
          marcas.push({k: "seg", x0: rx(r.lo), y0: ym, x1: rx(r.hi), y1: ym, c: cor.tinta2, lw: 2}, {k: "pt", x: rx(r.p), y: ym, raio: 4.5, c: cor.tinta});
          eixos.push({t: pc(r.p), x: rx(r.hi) + 6 > r1 - 30 ? rx(r.lo) - 6 : rx(r.hi) + 6, y: ym, al: rx(r.hi) + 6 > r1 - 30 ? "right" : "left", s: 11});
        }
      });
      eixos.push({t: "● sentido Niterói (acima)", x: esq, y: 12, al: "left", c: cor["Niterói"]}, {t: "● sentido Rio (abaixo)", x: est ? W - 8 : esq + 220, y: 12, al: est ? "right" : "left", c: cor.Rio});
    } else if (s.vista === "semana") {
      // A5: matriz hora × dia da semana. Cada célula empilha suas ocorrências: a altura da pilha é a contagem.
      const esq = est ? 34 : 44, topo = 40, nc = est ? 7 : 24, nl = est ? 24 : 7;
      const cw = (W - esq - 8) / nc, ch = (H - topo - 8) / nl;
      for (let dd = 0; dd < 7; dd++) {
        for (let h = 0; h < 24; h++) {
          const [ci, li] = est ? [dd, h] : [h, dd];
          const x = esq + ci * cw, y = topo + li * ch;
          marcas.push({k: "ret", x: x + 1, y: y + 1, w: cw - 2, h: ch - 2, c: cor.fundo});
          cels.push({g: grupos.get(`${dd * 24 + h}`) ?? [], modo: "v", p: x + 2, larg: cw - 4, base: y + ch - 2, dir: -1, esp: ch - 4});
        }
        eixos.push(est ? {t: DIAS[dd], x: esq + dd * cw + cw / 2, y: topo - 10, al: "center"} : {t: DIAS[dd], x: esq - 8, y: topo + dd * ch + ch / 2, al: "right"});
      }
      for (let h = 0; h < 24; h += est ? 1 : 3) eixos.push(est ? {t: `${h}h`, x: esq - 6, y: topo + h * ch + ch / 2, al: "right", s: 11} : {t: `${h}h`, x: esq + h * cw + cw / 2, y: topo - 10, al: "center"});
      legenda(12);
    } else {
      const pk = passoKm();
      const doms = {
        km: Array.from({length: 14 / pk}, (_, i) => 321 + i * pk),
        hora: Array.from({length: 24}, (_, i) => i),
        ano: anos
      }[s.vista];
      const ini = est ? 34 : 28, fim = (est ? H : W) - 12, passo = (fim - ini) / doms.length;
      const meio = (est ? W : H) / 2, folga = est ? 22 : 13;
      const disp = meio - folga - (est ? 6 : 28);
      if (s.vista === "km") regua = {est, ini, passo, doms, pk};
      const pos = (v) => ini + doms.indexOf(v) * passo;
      if (s.vista === "ano") {
        // A1, A2b: as duas mudanças de registro ficam marcadas no próprio eixo.
        if (doms.includes(2017) && doms.includes(2018)) {
          marcas.push(est ? {k: "ret", x: 0, y: pos(2017), w: W, h: 2 * passo, c: cor.fundo} : {k: "ret", x: pos(2017), y: 0, w: 2 * passo, h: H, c: cor.fundo});
          eixos.push(est ? {t: "registro inflado", x: W - 6, y: pos(2017) + 10, al: "right", s: 11} : {t: "2017–18: registro inflado", x: pos(2017) + passo, y: 14, al: "center", s: 11});
        }
        if (doms.includes(2020) && doms.includes(2021)) {
          marcas.push(est ? {k: "seg", x0: 0, y0: pos(2021), x1: W, y1: pos(2021), c: cor.eixo, lw: 1, tr: 1} : {k: "seg", x0: pos(2021), y0: 0, x1: pos(2021), y1: H, c: cor.eixo, lw: 1, tr: 1});
          eixos.push(est ? {t: "cabeceiras → acesso", x: W - 6, y: pos(2021) + 10, al: "right", s: 11} : {t: "2021: cabeceiras viram acesso", x: pos(2021) + 6, y: 14, al: "left", s: 11});
        }
        eixos.push({t: "cheio: com vítima · claro: sem vítima", x: (est ? W : W) - 8, y: H - 10, al: "right", s: 11});
      }
      doms.forEach((v, i) => {
        const p = ini + i * passo;
        const rot = s.vista === "km" ? (v % 1 ? "" : est ? v : v === 321 ? "321 Niterói" : v === 334 ? "334 Rio" : v) : s.vista === "hora" ? (est || v % 2 === 0 ? `${v}h` : "") : est ? v : `${v}`;
        if (rot !== "") eixos.push(est ? {t: `${rot}`, x: meio, y: p + passo / 2, al: "center"} : {t: `${rot}`, x: p + passo / 2, y: meio, al: "center"});
        SENTIDOS.forEach((se, j) => cels.push({g: grupos.get(`${v}|${se}`) ?? [], modo: est ? "h" : "v", p, larg: passo - Math.min(3, passo * 0.15), base: meio + (j ? folga : -folga), dir: j ? 1 : -1, esp: disp}));
      });
      eixos.push(est ? {t: "← sentido Niterói", x: 6, y: 14, al: "left", c: cor["Niterói"]} : {t: "↑ sentido Niterói", x: 8, y: 14, al: "left", c: cor["Niterói"]});
      eixos.push(est ? {t: "sentido Rio →", x: W - 6, y: s.vista === "ano" ? H - 26 : 14, al: "right", c: cor.Rio} : {t: "↓ sentido Rio", x: 8, y: H - 12, al: "left", c: cor.Rio});
      if (s.vista === "km" && est) eixos.push({t: "Niterói", x: meio, y: 22, al: "center", f: 1});
    }
    // Maior passo de ponto que cabe em todas as células.
    let p = 7;
    const cabe = () => cels.every((c) => {
      const porFila = Math.max(1, Math.floor((c.modo === "linha" ? c.esp : c.larg) / p));
      return Math.ceil(c.g.length / porFila) * p <= (c.modo === "linha" ? c.larg : c.esp);
    });
    while (p > 1 && !cabe()) p -= 0.2;
    for (const c of cels) {
      const porFila = Math.max(1, Math.floor((c.modo === "linha" ? c.esp : c.larg) / p));
      c.g.forEach((d, i) => {
        const a = (i % porFila + 0.5) * p, b = (Math.floor(i / porFila) + 0.5) * p;
        if (c.modo === "linha") [d.tx, d.ty] = [c.x + b, c.y + a];
        else if (c.modo === "v") [d.tx, d.ty] = [c.p + a, c.base + c.dir * b];
        else [d.tx, d.ty] = [c.base + c.dir * b, c.p + a];
      });
    }
    return p;
  }

  function pintar(p) {
    const dpr = devicePixelRatio || 1;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    for (const m of marcas) {
      if (m.k === "ret") { ctx.fillStyle = m.c; ctx.fillRect(m.x, m.y, m.w, m.h); }
    }
    for (const m of marcas) {
      if (m.k !== "seg") continue;
      ctx.strokeStyle = m.c; ctx.lineWidth = m.lw; ctx.setLineDash(m.tr ? [4, 4] : []);
      ctx.beginPath(); ctx.moveTo(m.x0, m.y0); ctx.lineTo(m.x1, m.y1); ctx.stroke();
    }
    ctx.setLineDash([]);
    for (const m of marcas) {
      if (m.k !== "pt") continue;
      ctx.fillStyle = m.c; ctx.beginPath(); ctx.arc(m.x, m.y, m.raio, 0, 6.2832); ctx.fill();
    }
    const lado = Math.max(1, p * 0.82);
    for (const se of SENTIDOS) {
      ctx.fillStyle = cor[se];
      for (const d of linhas) {
        if (d.sentido !== se || d.a < 0.02) continue;
        ctx.globalAlpha = d.a * (fraco(d) ? 0.3 : 1);
        ctx.beginPath();
        ctx.arc(d.x, d.y, lado / 2, 0, 6.2832);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
    ctx.textBaseline = "middle";
    for (const e of eixos) {
      ctx.textAlign = e.al;
      ctx.font = `${e.c || e.f ? 700 : 400} ${e.s ?? 13}px system-ui, sans-serif`;
      // Texto sempre em cor de texto; a cor do sentido vai só no marcador.
      ctx.fillStyle = e.c || e.f ? cor.tinta : cor.tinta2;
      ctx.fillText(e.t, e.x, e.y);
      if (e.c) {
        const w = ctx.measureText(e.t).width;
        const x0 = e.al === "right" ? e.x - w : e.x;
        ctx.fillStyle = e.c;
        ctx.fillRect(x0, e.y + 8, w, 3);
      }
    }
  }

  let passo = 4, ultimos = [];
  function mover(vis, jaPronto = false) {
    ultimos = vis;
    const on = new Set(vis.map((d) => d.id));
    passo = layout(vis);
    for (const d of linhas) {
      d.x0 = d.x; d.y0 = d.y; d.a0 = d.a;
      d.ta = on.has(d.id) ? 1 : 0;
      if (!d.ta) { d.tx = d.x; d.ty = d.y; }
      if (!d.a0) { d.x0 = d.tx; d.y0 = d.ty; }
    }
    cancelAnimationFrame(quadro);
    const dur = reduz.matches || jaPronto ? 0 : 900, t0 = performance.now();
    const fase = (t) => {
      const k = dur ? Math.min(1, (t - t0) / dur) : 1;
      const e = k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2;
      for (const d of linhas) {
        d.x = d.x0 + (d.tx - d.x0) * e;
        d.y = d.y0 + (d.ty - d.y0) * e;
        d.a = d.a0 + (d.ta - d.a0) * e;
      }
      pintar(passo);
      if (k < 1) quadro = requestAnimationFrame(fase);
    };
    if (dur) quadro = requestAnimationFrame(fase);
    else fase(t0);
  }

  function dimensionar() {
    W = Math.max(280, palco.clientWidth);
    H = W < 560 ? 620 : 480;
    const dpr = devicePixelRatio || 1;
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    canvas.style.width = `${W}px`;
    canvas.style.height = `${H}px`;
  }

  // Filtro em SQL; os pontos seguem os ids retornados.
  function onde() {
    const c = [`ano between ${+s.de} and ${+s.ate}`, `km >= ${+s.km0} and (km < ${+s.km1} or ${+s.km1} = 335)`];
    if (s.sentido) c.push(`sentido = '${s.sentido}'`);
    if (s.natureza) c.push(`natureza = '${s.natureza}'`);
    if (s.vitima) c.push("vitima");
    if (s.vista === "ano") c.push("miolo"); // A2b: anos só se comparam no trecho comum
    return c.join(" and ");
  }
  const tabela = (cols, rows) => html`<table><thead><tr>${cols.map((c) => html`<th scope="col">${c}</th>`)}</tr></thead><tbody>${rows.map((r) => html`<tr>${r.map((x, i) => (i ? html`<td>${x}</td>` : html`<th scope="row">${x}</th>`))}</tr>`)}</tbody></table>`;

  let turno = 0;
  async function atualizar() {
    const meu = ++turno;
    if (+s.de > +s.ate) [s.de, s.ate] = [s.ate, s.de];
    if (+s.km0 > +s.km1) [s.km0, s.km1] = [s.km1, s.km0];
    for (const k in sel) sel[k].value = s[k];
    // previne o intervalo invertido em vez de corrigi-lo calado.
    for (const o of sel.de.options) o.disabled = +o.value > +s.ate;
    for (const o of sel.ate.options) o.disabled = +o.value < +s.de;
    for (const o of sel.km0.options) o.disabled = +o.value >= +s.km1;
    for (const o of sel.km1.options) o.disabled = +o.value <= +s.km0;
    const ativos = [s.sentido, s.natureza, s.vitima, s.de !== PADRAO.de || s.ate !== PADRAO.ate, s.km0 !== PADRAO.km0 || s.km1 !== PADRAO.km1].filter(Boolean).length;
    rotFiltros.textContent = ativos ? `Filtros · ${ativos} ativo${ativos > 1 ? "s" : ""}` : "Filtros";
    palco.classList.toggle("arrastavel", s.vista === "km");
    const q = new URLSearchParams();
    for (const k in PADRAO) if (s[k] !== PADRAO[k]) q.set(k, s[k]);
    history.replaceState(null, "", location.pathname + (`${q}` ? `?${q}` : ""));
    reset.disabled = Object.keys(PADRAO).every((k) => k === "vista" || s[k] === PADRAO[k]);
    dica.hidden = true;

    const pk = passoKm();
    const eixo = {km: `least(floor(km / ${pk}) * ${pk}, ${335 - pk})::double`, semana: "dsem * 24 + hora"}[s.vista] ?? s.vista;
    const [ids, agg, [tot], ult] = (await Promise.all([
      db.query(`select id from o where ${onde()}`),
      db.query(`select ${eixo} as k, count(*) filter (where sentido = 'Niterói')::int as nit, count(*) filter (where sentido = 'Rio')::int as rio, count(*) filter (where vitima)::int as vit from o where ${onde()} group by 1 order by ${s.vista === "natureza" ? "count(*) desc" : "1"}`),
      db.query(`select count(*)::int as n, count(*) filter (where vitima)::int as vit, coalesce(sum(feridos), 0)::int as fer, coalesce(sum(mortos), 0)::int as mor, count(*) filter (where sentido = 'Niterói')::int as nit from o where ${onde()}`),
      db.query(`select dia, hora, sentido, km, natureza, vitima from o where ${onde()} order by dia desc, hora desc limit 100`)
    ])).map((r) => Array.from(r));
    if (meu !== turno) return;
    const on = new Set(ids.map((d) => Number(d.id)));
    const vis = linhas.filter((d) => on.has(d.id));
    const n = Number(tot.n), pct = (a) => `${nf.format(Math.round((100 * a) / n))}%`;
    const nome = (k) => s.vista === "km" ? `km ${nf.format(Number(k))}` : s.vista === "hora" ? `${k}h` : s.vista === "semana" ? `${DIAS[Math.floor(k / 24)]} ${k % 24}h` : `${k}`;
    icNat = new Map(s.vista === "natureza" ? agg.map((d) => {
      const tot = Number(d.nit) + Number(d.rio), [lo, hi] = wilson(Number(d.vit), tot);
      return [d.k, {p: Number(d.vit) / tot, lo, hi}];
    }) : []);

    if (!n) {
      resumo.textContent = "Nenhuma ocorrência com esses filtros. Use “Limpar filtros”.";
      kpis.replaceChildren();
      tAgg.replaceChildren();
      tReg.replaceChildren();
    } else {
      const maior = (c) => agg.reduce((a, d) => (Number(d[c]) > Number(a[c]) ? d : a));
      const frase = (c, se) => (Number(maior(c)[c]) ? `no sentido ${se}, ${nome(maior(c).k)} (${nf.format(Number(maior(c)[c]))})` : "");
      resumo.textContent = `${nf.format(n)} ocorrências. Maior concentração: ${[frase("nit", "Niterói"), frase("rio", "Rio")].filter(Boolean).join("; ")}.`;
      kpis.replaceChildren(
        html`<div><dt>Ocorrências</dt><dd>${nf.format(n)}</dd></div>`,
        html`<div><dt>Com vítima</dt><dd>${pct(Number(tot.vit))}<small>com ferido ou morto ÷ total</small></dd></div>`,
        html`<div><dt>Sentido Niterói</dt><dd>${pct(Number(tot.nit))}<small>do total filtrado</small></dd></div>`,
        html`<div><dt>Feridos e mortos</dt><dd>${nf.format(Number(tot.fer))} e ${nf.format(Number(tot.mor))}</dd></div>`
      );
      if (s.vista === "semana") {
        const m = new Map(agg.map((d) => [Number(d.k), Number(d.nit) + Number(d.rio)]));
        tAgg.replaceChildren(tabela(["Dia", ...Array.from({length: 24}, (_, h) => `${h}h`)], DIAS.map((dn, dd) => [dn, ...Array.from({length: 24}, (_, h) => nf.format(m.get(dd * 24 + h) ?? 0))])));
      } else if (s.vista === "natureza") {
        tAgg.replaceChildren(tabela(["Natureza", "Sentido Niterói", "Sentido Rio", "Com vítima", "% com vítima (IC 95%)"], agg.map((d) => {
          const r = icNat.get(d.k);
          return [d.k, nf.format(Number(d.nit)), nf.format(Number(d.rio)), nf.format(Number(d.vit)), `${pc(r.p)} (${pc(r.lo)} a ${pc(r.hi)})`];
        })));
      } else {
        tAgg.replaceChildren(tabela([VISTAS[s.vista], "Sentido Niterói", "Sentido Rio", "Com vítima"], agg.map((d) => [nome(d.k), nf.format(Number(d.nit)), nf.format(Number(d.rio)), nf.format(Number(d.vit))])));
      }
      tReg.replaceChildren(tabela(["Data", "Hora", "Sentido", "km", "Natureza", "Vítima"], ult.map((d) => [d.dia.split("-").reverse().join("/"), `${d.hora}h`, d.sentido, nf.format(Number(d.km)), d.natureza, d.vitima ? "sim" : "não"])));
    }
    const fimSerie = `${anos.at(-1)} vai até ${MESES[+meta.ate.slice(5, 7) - 1]}`;
    nota.textContent = {
      ano: `Só km 322–334, trecho comum a todos os anos. Compare pelos pontos cheios (com vítima). ${fimSerie}.`,
      km: (pk === 1
        ? "1 km por coluna: até 2020 o km vinha inteiro. De 2021 em diante, meio km."
        : "Meio km por coluna.") + (estreito ? "" : " Arraste para filtrar um trecho."),
      hora: "Contagem, sem dividir pelo tráfego.",
      semana: "Altura da pilha = ocorrências naquela hora e dia da semana.",
      natureza: s.vitima ? `${meta.tipos_originais} grafias reunidas em ${naturezas.length} naturezas.` : `${estreito ? "Abaixo de cada nome" : "À direita"}: % com vítima e IC 95%.`
    }[s.vista];
    canvas.setAttribute("aria-label", `${resumo.textContent} Os mesmos dados estão na tabela abaixo.`);
    mover(vis);
  }

  // arrastar na vista por km filtra o trecho (mouse e caneta; no toque o gesto é de rolagem).
  let arrasto = null;
  const coord = (e) => { const r = canvas.getBoundingClientRect(); return regua.est ? e.clientY - r.top : e.clientX - r.left; };
  palco.onpointerdown = (e) => {
    if (s.vista !== "km" || !regua || e.pointerType === "touch" || e.button !== 0) return;
    arrasto = {a: coord(e), b: coord(e)};
    palco.setPointerCapture(e.pointerId);
  };
  palco.onpointercancel = () => { arrasto = null; marca.hidden = true; };
  palco.onpointerup = () => {
    if (!arrasto) return;
    const a = Math.min(arrasto.a, arrasto.b), b = Math.max(arrasto.a, arrasto.b);
    arrasto = null;
    marca.hidden = true;
    if (b - a < 6) return;
    const i = (c) => Math.max(0, Math.min(regua.doms.length - 1, Math.floor((c - regua.ini) / regua.passo)));
    s.km0 = String(Math.floor(regua.doms[i(a)]));
    s.km1 = String(Math.min(335, Math.max(+s.km0 + 1, Math.ceil(regua.doms[i(b)] + regua.pk))));
    atualizar();
  };
  palco.onpointermove = (e) => {
    if (arrasto) {
      arrasto.b = coord(e);
      const a = Math.min(arrasto.a, arrasto.b), b = Math.max(arrasto.a, arrasto.b);
      Object.assign(marca.style, regua.est ? {left: "0", right: "0", top: `${a}px`, height: `${b - a}px`, bottom: "auto", width: "auto"} : {top: "0", bottom: "0", left: `${a}px`, width: `${b - a}px`, right: "auto", height: "auto"});
      marca.hidden = false;
      dica.hidden = true;
      return;
    }
    const r = canvas.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
    let alvo = null, best = 100;
    for (const d of linhas) {
      if (d.a < 0.9) continue;
      const q = (d.x - mx) ** 2 + (d.y - my) ** 2;
      if (q < best) { best = q; alvo = d; }
    }
    dica.hidden = !alvo;
    if (!alvo) return;
    dica.textContent = `${alvo.dia.split("-").reverse().join("/")}, ${alvo.hora}h · km ${nf.format(alvo.km)} · sentido ${alvo.sentido} · ${alvo.natureza}${alvo.vitima ? " · com vítima" : ""}`;
    dica.style.left = `${Math.min(Math.max(0, mx - 110), W - 230)}px`;
    dica.style.top = `${my > 80 ? my - 64 : my + 18}px`;
  };
  palco.onpointerleave = () => (dica.hidden = true);
  for (const k in sel) sel[k].onchange = () => { s[k] = sel[k].value; atualizar(); };
  reset.onclick = () => {
    Object.assign(s, {...PADRAO, vista: s.vista});
    sel.sentido.focus();
    atualizar();
  };
  escuro.addEventListener("change", () => { lerCor(); pintar(passo); });
  lerCor();
  dimensionar();
  let w0 = palco.clientWidth;
  new ResizeObserver(() => {
    if (palco.clientWidth === w0) return;
    w0 = palco.clientWidth;
    dimensionar();
    mover(ultimos, true); // redesenha já, sem clarão nem nova consulta
  }).observe(palco);
  await atualizar();
}
