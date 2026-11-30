"""Exporta la interfaz de la proyección del costo de energía a un solo archivo HTML.

El HTML se abre con doble clic en cualquier navegador, sin instalar nada y sin internet: trae los
datos de 2018 y la librería de gráficos (plotly.js) dentro del mismo archivo.

Uso, desde esta carpeta y después de ejecutar "Trabajo BI-ML.ipynb":

    python exportar_interfaz_html.py

Genera "Interfaz.html" en la carpeta principal del trabajo.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from plotly.offline import get_plotlyjs

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
SALIDA = RAIZ / "Interfaz.html"
ZONA = "Europe/Madrid"
H_TODOS = list(range(1, 10))


def lista(serie, decimales=2):
    # Serie a lista JSON, con los faltantes como null.
    return [None if pd.isna(v) else round(float(v), decimales) for v in serie]


proy = pd.read_csv(DATOS / "proyecciones_2018.csv")
proy["objetivo"] = pd.to_datetime(proy["objetivo"], utc=True).dt.tz_convert(ZONA)
resumen = json.loads((DATOS / "resumen_modelos.json").read_text(encoding="utf-8"))

# Una posición por hora de 2018; cada pronóstico se guarda en la posición de su hora objetivo
horas = pd.DatetimeIndex(sorted(proy["objetivo"].unique()))
por_hora = proy[proy["h"] == 1].set_index("objetivo").reindex(horas)
datos = {
    "t": list(horas.strftime("%Y-%m-%d %H:%M")),
    "real": lista(por_hora["precio_real"]),
    "md": lista(por_hora["mercado_diario"]),
    "cons": lista(por_hora["consumo_mw"], 3),
    "xgb": {}, "regla": {}, "pers": {}, "rango": {},
    "rangosTotal": resumen["rangos_total_10mw"],
    "mwMedio": resumen["mw_medio"],
}
mae, cobertura = {}, {}
for h in H_TODOS:
    parte = proy[proy["h"] == h].set_index("objetivo").reindex(horas)
    datos["xgb"][h] = lista(parte["xgboost"])
    datos["regla"][h] = lista(parte["regla"])
    datos["pers"][h] = lista(parte["persistencia"])
    datos["rango"][h] = [round(float((parte["inferior"] - parte["xgboost"]).median()), 3),
                         round(float((parte["superior"] - parte["xgboost"]).median()), 3)]
    mae[h] = {m: round(float((parte[m] - parte["precio_real"]).abs().mean()), 3)
              for m in ["xgboost", "regla", "mercado_diario", "persistencia"]}
    cobertura[h] = round(float(100 * parte["precio_real"].between(parte["inferior"], parte["superior"]).mean()), 1)
datos["mae"], datos["cobertura"] = mae, cobertura

PLANTILLA = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Proyección del costo de energía</title>
<style>
  :root { --navy: #223c6a; --teal: #00a896; --orange: #e69b0a; --grey: #a0a0a0; --tinta: #1f2733; --suave: #5b6573;
          --linea: #e3e6eb; --fondo: #f5f6f8; --blanco: #ffffff; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif; color: var(--tinta);
         background: var(--fondo); }
  header { background: var(--navy); color: white; padding: 18px 24px; }
  header h1 { margin: 0; font-size: 22px; font-weight: 600; }
  header p { margin: 6px 0 0; font-size: 13px; opacity: .85; max-width: 980px; line-height: 1.45; }
  main { max-width: 1240px; margin: 0 auto; padding: 16px; }
  .pestanas { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
  .pestanas button { border: 1px solid var(--linea); background: var(--blanco); color: var(--tinta); padding: 9px 16px;
                     border-radius: 8px; font-size: 14px; cursor: pointer; }
  .pestanas button.activa { background: var(--navy); color: white; border-color: var(--navy); }
  .panel { display: none; } .panel.activo { display: block; }
  .tarjeta { background: var(--blanco); border: 1px solid var(--linea); border-radius: 10px; padding: 14px 16px; margin-bottom: 14px; }
  .controles { display: flex; flex-wrap: wrap; gap: 14px 22px; align-items: flex-end; }
  .controles label { display: flex; flex-direction: column; gap: 5px; font-size: 12.5px; color: var(--suave); }
  .controles input, .controles select { font-size: 14px; padding: 6px 8px; border: 1px solid #cfd4db; border-radius: 6px;
                                        background: white; color: var(--tinta); min-width: 120px; }
  .controles input[type="checkbox"] { min-width: 0; margin: 0; }
  .controles .checks { display: flex; flex-wrap: wrap; flex-direction: row; gap: 14px; align-items: center; color: var(--tinta); font-size: 13.5px; }
  .controles .checks span { display: inline-flex; gap: 5px; align-items: center; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 14px; }
  .kpi { background: var(--blanco); border: 1px solid var(--linea); border-radius: 10px; padding: 12px 14px; }
  .kpi .etiqueta { font-size: 12.5px; color: var(--suave); }
  .kpi .valor { font-size: 24px; font-weight: 600; color: var(--navy); margin-top: 4px; font-variant-numeric: tabular-nums; }
  .kpi .nota { font-size: 12.5px; color: var(--suave); margin-top: 3px; }
  .aviso { border-radius: 8px; padding: 10px 14px; font-size: 13.5px; margin-bottom: 14px; }
  .aviso.alerta { background: #fff4de; border: 1px solid #f2cf8a; }
  .aviso.info { background: #eaf3fb; border: 1px solid #c4dcf2; }
  .aviso.error { background: #fdecee; border: 1px solid #f3c2c8; }
  table { border-collapse: collapse; width: 100%; font-size: 13.5px; font-variant-numeric: tabular-nums; }
  th, td { padding: 7px 10px; border-bottom: 1px solid var(--linea); text-align: right; }
  th { color: var(--suave); font-weight: 600; background: #fafbfc; }
  th:first-child, td:first-child { text-align: left; }
  .tabla { overflow-x: auto; }
  .grafico { width: 100%; height: 400px; }
  h2 { font-size: 15px; margin: 0 0 8px; color: var(--tinta); }
  .pie { font-size: 12.5px; color: var(--suave); line-height: 1.5; margin-top: 8px; }
</style>
</head>
<body>
<header>
  <h1>Proyección del costo de energía de las próximas horas</h1>
  <p>Trabajo BI-ML 2026-1 · Un comprador a precio horario en España. Son las proyecciones de 2018, el año de prueba:
     cada una usa solo lo que se conocía al terminar la hora desde la que se proyecta. El consumo tiene la forma horaria
     de la demanda nacional, y el rango del 80 % sale de los errores del modelo en la validación de 2017.</p>
</header>
<main>
  <div class="pestanas">
    <button class="activa" data-panel="p-proy">Proyección</button>
    <button data-panel="p-hor">Predicción vs. real por horizonte</button>
    <button data-panel="p-des">Desempeño en 2018</button>
  </div>

  <section id="p-proy" class="panel activo">
    <div class="tarjeta controles">
      <label>Fecha<input type="date" id="fecha" value="2018-11-20" min="2018-01-01" max="2018-12-31"></label>
      <label>Al terminar la hora<select id="hora"></select></label>
      <label>Horas a proyectar<select id="nhoras"></select></label>
      <label>Consumo medio (MW)<input type="number" id="mw" value="10" min="0.1" step="1"></label>
      <label>Comparar con
        <span class="checks">
          <span><input type="checkbox" id="c-regla">Mercado diario + desvío de ahora</span>
          <span><input type="checkbox" id="c-md" checked>Mercado diario</span>
          <span><input type="checkbox" id="c-pers">Persistencia</span>
        </span>
      </label>
      <label class="checks"><span><input type="checkbox" id="c-real" checked>Mostrar lo que realmente ocurrió</span></label>
    </div>
    <div id="proy-mensaje"></div>
    <div id="proy-contenido">
      <div class="kpis" id="kpis"></div>
      <div id="alerta"></div>
      <div class="tarjeta"><div id="g-proy" class="grafico"></div></div>
      <div class="tarjeta tabla"><table id="t-proy"></table></div>
    </div>
  </section>

  <section id="p-hor" class="panel">
    <div class="tarjeta controles">
      <label>Horizonte: con cuántas horas de anticipación se pronosticó<select id="hsel"></select></label>
      <label>Semana desde<input type="date" id="semana" value="2018-02-05" min="2018-01-01" max="2018-12-24"></label>
    </div>
    <div class="kpis" id="kpis-h"></div>
    <div class="tarjeta"><div id="g-semana" class="grafico"></div></div>
    <div class="tarjeta"><h2 id="t-disp"></h2><div id="g-disp" class="grafico"></div></div>
  </section>

  <section id="p-des" class="panel">
    <div class="tarjeta"><h2>Error del precio según el horizonte (MAE, €/MWh)</h2><div id="g-mae" class="grafico"></div></div>
    <div class="tarjeta tabla"><table id="t-des"></table>
      <div class="pie">La cobertura es el porcentaje de horas de 2018 en que el precio real cayó dentro del rango del 80 %.
        Si el rango es honesto debería ser cercana al 80 %; no es una garantía.</div></div>
  </section>
</main>

<script>__PLOTLY__</script>
<script>
const D = __DATOS__;
const N = D.t.length, H = [1, 2, 3, 4, 5, 6, 7, 8, 9];
const C = {modelo: "#257de0", teal: "#00a896", orange: "#e69b0a", grey: "#a0a0a0"};
const NOMBRE = {xgboost: "XGBoost", regla: "Mercado diario + desvío de ahora", mercado_diario: "Mercado diario", persistencia: "Persistencia"};
const $ = id => document.getElementById(id);

function num(v, d = 1) {
  // 1234.56 -> "1.234,6": formato numérico en español
  if (v === null || v === undefined || isNaN(v)) return "–";
  const [e, f] = Math.abs(v).toFixed(d).split(".");
  return (v < 0 ? "-" : "") + e.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (f ? "," + f : "");
}
const eur = v => num(v, 0) + " €";
const suma = a => a.reduce((s, v) => s + v, 0);
function diseno(extra = {}) {
  // Configuración nueva en cada llamada, para que ningún gráfico comparta sus ejes con otro
  return {margin: {l: 55, r: 15, t: 10, b: 45}, separators: ",.", plot_bgcolor: "white", paper_bgcolor: "white",
          hovermode: "x unified", legend: {orientation: "h", y: 1.12, x: 0},
          yaxis: {title: "€/MWh", gridcolor: "#e8e8e8", zeroline: false}, xaxis: {gridcolor: "#f0f0f0"},
          font: {family: "Segoe UI, system-ui, Arial, sans-serif", size: 12}, ...extra};
}
const CONFIG = {displaylogo: false, responsive: true};
const kpi = (etiqueta, valor, nota = "") =>
  `<div class="kpi"><div class="etiqueta">${etiqueta}</div><div class="valor">${valor}</div><div class="nota">${nota}</div></div>`;


// ---------------- Proyección desde una hora ----------------
for (let h = 0; h < 24; h++) $("hora").insertAdjacentHTML("beforeend",
  `<option value="${h}" ${h === 7 ? "selected" : ""}>${String(h).padStart(2, "0")}:00</option>`);
H.forEach(n => $("nhoras").insertAdjacentHTML("beforeend",
  `<option value="${n}" ${n === 9 ? "selected" : ""}>${n} ${n === 1 ? "hora" : "horas"}</option>`));

function proyeccion() {
  const n = +$("nhoras").value, HN = H.slice(0, n);
  const k = D.t.indexOf(`${$("fecha").value} ${String($("hora").value).padStart(2, "0")}:00`);
  if (k < 0 || k + n >= N) {
    $("proy-mensaje").innerHTML = `<div class="aviso error">No hay una proyección completa para esa fecha y hora. Puede ser una hora
      que no existe por el cambio de hora, o una de las últimas horas de 2018, cuyas horas siguientes ya son de 2019.</div>`;
    $("proy-contenido").style.display = "none";
    return;
  }
  $("proy-mensaje").innerHTML = "";
  $("proy-contenido").style.display = "block";
  const mw = Math.max(parseFloat($("mw").value) || D.mwMedio, 0.1), esc = mw / D.mwMedio, real = $("c-real").checked;
  const pos = HN.map(h => k + h), x = pos.map(p => D.t[p]);
  const pred = HN.map(h => D.xgb[h][k + h]);
  const inf = HN.map((h, i) => pred[i] + D.rango[h][0]), sup = HN.map((h, i) => pred[i] + D.rango[h][1]);
  const cons = pos.map(p => D.cons[p] * esc), precioReal = pos.map(p => D.real[p]);
  const costo = pred.map((v, i) => v * cons[i]), costoReal = precioReal.map((v, i) => v * cons[i]);
  const total = suma(costo), totalReal = suma(costoReal);
  const iCara = pred.indexOf(Math.max(...pred));

  const plazo = n === 1 ? "1 hora" : `${n} horas`, rango = D.rangosTotal[n];
  let html = kpi(`Costo proyectado, ${plazo}`, eur(total), `consumo medio de ${num(mw, 1)} MW`);
  html += kpi("Rango del 80 %", `${eur(total + rango[0] * esc)} a ${eur(total + rango[1] * esc)}`);
  html += real ? kpi("Costo real", eur(totalReal), `${totalReal - total >= 0 ? "+" : "-"}${eur(Math.abs(totalReal - total))} frente a lo proyectado`)
               : kpi("Precio medio proyectado", `${num(suma(pred) / n)} €/MWh`);
  html += kpi("Hora más cara proyectada", x[iCara].slice(11), `${num(pred[iCara])} €/MWh`);
  $("kpis").innerHTML = html;

  // Alerta de horas caras: percentil 90 del precio real de los últimos 30 días, conocido en t
  const historia = D.real.slice(Math.max(0, k - 719), k + 1).filter(v => v !== null).sort((a, b) => a - b);
  const umbral = historia[Math.floor(0.9 * (historia.length - 1))];
  const caras = x.filter((_, i) => pred[i] > umbral).map(s => s.slice(11));
  $("alerta").innerHTML = caras.length
    ? `<div class="aviso alerta">Horas caras: ${caras.join(", ")}. Su precio proyectado supera ${num(umbral)} €/MWh, el percentil 90 de los últimos 30 días.</div>`
    : `<div class="aviso info">${n === 1 ? "La próxima hora no supera" : `Ninguna de las próximas ${n} horas supera`} ${num(umbral)} €/MWh, el percentil 90 de los últimos 30 días.</div>`;

  const antes = []; for (let p = Math.max(0, k - 23); p <= k; p++) antes.push(p);
  const trazas = [
    {x: x.concat([...x].reverse()), y: sup.concat([...inf].reverse()), fill: "toself", fillcolor: "rgba(37,125,224,0.16)",
     line: {width: 0}, mode: "lines", name: "Rango del 80 %", hoverinfo: "skip", type: "scatter"},
    {x: antes.map(p => D.t[p]), y: antes.map(p => D.real[p]), name: "Precio real conocido", mode: "lines", line: {color: "black", width: 2}, type: "scatter"},
  ];
  if ($("c-regla").checked) trazas.push({x, y: HN.map(h => D.regla[h][k + h]), name: NOMBRE.regla, mode: "lines", line: {color: C.teal, dash: "dash", width: 1.6}, type: "scatter"});
  if ($("c-md").checked) trazas.push({x, y: pos.map(p => D.md[p]), name: NOMBRE.mercado_diario, mode: "lines", line: {color: C.orange, dash: "dot", width: 1.6}, type: "scatter"});
  if ($("c-pers").checked) trazas.push({x, y: HN.map(h => D.pers[h][k + h]), name: NOMBRE.persistencia, mode: "lines", line: {color: C.grey, dash: "dashdot", width: 1.6}, type: "scatter"});
  trazas.push({x, y: pred, name: "Proyección (XGBoost)", mode: "lines+markers", line: {color: C.modelo, width: 3}, type: "scatter"});
  if (real) trazas.push({x, y: precioReal, name: "Precio real, conocido después", mode: "lines", line: {color: "black", dash: "dash", width: 2}, type: "scatter"});
  Plotly.newPlot("g-proy", trazas, diseno(), CONFIG);

  let tabla = "<tr><th>Hora</th><th>Precio proyectado (€/MWh)</th><th>Rango del 80 % (€/MWh)</th><th>Consumo (MW)</th><th>Costo proyectado</th>"
            + (real ? "<th>Precio real (€/MWh)</th><th>Costo real</th>" : "") + "</tr>";
  HN.forEach((h, i) => {
    tabla += `<tr><td>${x[i].slice(11)}</td><td>${num(pred[i])}</td><td>${num(inf[i])} a ${num(sup[i])}</td><td>${num(cons[i])}</td><td>${eur(costo[i])}</td>`
           + (real ? `<td>${num(precioReal[i])}</td><td>${eur(costoReal[i])}</td>` : "") + "</tr>";
  });
  $("t-proy").innerHTML = tabla;
}
["fecha", "hora", "nhoras", "mw", "c-regla", "c-md", "c-pers", "c-real"].forEach(id => $(id).addEventListener("input", proyeccion));

// ---------------- Predicción frente al valor real, por horizonte ----------------
H.forEach(h => $("hsel").insertAdjacentHTML("beforeend", `<option value="${h}">${h} h</option>`));

function horizonte() {
  const h = +$("hsel").value;
  let ini = D.t.findIndex(s => s.startsWith($("semana").value));
  if (ini < 0) ini = 0;
  const pos = []; for (let p = ini; p < Math.min(N, ini + 168); p++) pos.push(p);
  const x = pos.map(p => D.t[p]), real = pos.map(p => D.real[p]);
  const mae = serie => suma(pos.map((p, i) => Math.abs(serie[p] - real[i]))) / pos.length;
  $("kpis-h").innerHTML = kpi("MAE de la semana: XGBoost", `${num(mae(D.xgb[h]), 2)} €/MWh`)
    + kpi(`MAE de la semana: ${NOMBRE.regla}`, `${num(mae(D.regla[h]), 2)} €/MWh`)
    + kpi("MAE de la semana: Mercado diario", `${num(mae(D.md), 2)} €/MWh`);
  const inf = pos.map(p => D.xgb[h][p] + D.rango[h][0]), sup = pos.map(p => D.xgb[h][p] + D.rango[h][1]);
  Plotly.newPlot("g-semana", [
    {x: x.concat([...x].reverse()), y: sup.concat([...inf].reverse()), fill: "toself", fillcolor: "rgba(37,125,224,0.16)",
     line: {width: 0}, mode: "lines", name: "Rango del 80 %", hoverinfo: "skip", type: "scatter"},
    {x, y: real, name: "Precio real", line: {color: "black", width: 2}, type: "scatter"},
    {x, y: pos.map(p => D.regla[h][p]), name: NOMBRE.regla, line: {color: C.teal, dash: "dash", width: 1.4}, type: "scatter"},
    {x, y: pos.map(p => D.xgb[h][p]), name: `XGBoost, ${h} h antes`, line: {color: C.modelo, width: 2}, type: "scatter"},
  ], diseno({height: 420}), CONFIG);

  $("t-disp").textContent = `Todo 2018, horizonte ${h} h: predicho contra real`;
  const xs = D.xgb[h], lim = [Math.min(...D.real, ...xs) - 2, Math.max(...D.real, ...xs) + 2];
  Plotly.newPlot("g-disp", [
    {x: xs, y: D.real, mode: "markers", type: "scattergl", marker: {color: C.modelo, size: 3, opacity: 0.25}, name: "hora",
     hovertemplate: "predicho %{x:.1f} · real %{y:.1f} €/MWh<extra></extra>"},
    {x: lim, y: lim, mode: "lines", line: {color: C.orange, width: 1.5}, name: "predicción perfecta", type: "scatter"},
  ], diseno({hovermode: "closest", showlegend: false, xaxis: {title: "precio predicho por XGBoost (€/MWh)", gridcolor: "#e8e8e8"},
      yaxis: {title: "precio real (€/MWh)", gridcolor: "#e8e8e8"}}), CONFIG);
}
["hsel", "semana"].forEach(id => $(id).addEventListener("input", horizonte));

// ---------------- Desempeño en 2018 ----------------
function desempeno() {
  const estilo = {xgboost: [C.modelo, "solid", 3], regla: [C.teal, "dash", 2], mercado_diario: [C.orange, "dot", 2], persistencia: [C.grey, "dashdot", 2]};
  Plotly.newPlot("g-mae", Object.keys(NOMBRE).map(m => ({x: H.map(h => `${h} h`), y: H.map(h => D.mae[h][m]), name: NOMBRE[m],
    mode: "lines+markers", line: {color: estilo[m][0], dash: estilo[m][1], width: estilo[m][2]}, type: "scatter"})),
    diseno({xaxis: {type: "category", gridcolor: "#f0f0f0"}, yaxis: {title: "MAE (€/MWh)", rangemode: "tozero", gridcolor: "#e8e8e8"}}), CONFIG);
  let tabla = "<tr><th>Horizonte</th>" + Object.values(NOMBRE).map(n => `<th>${n}</th>`).join("") + "<th>Cobertura del rango del 80 %</th></tr>";
  H.forEach(h => { tabla += `<tr><td>${h} h</td>` + Object.keys(NOMBRE).map(m => `<td>${num(D.mae[h][m], 2)}</td>`).join("")
                            + `<td>${num(D.cobertura[h])} %</td></tr>`; });
  $("t-des").innerHTML = tabla;
}

// Pestañas: cada una dibuja sus gráficos al abrirse, cuando ya tiene su tamaño en pantalla
const DIBUJAR = {"p-proy": proyeccion, "p-hor": horizonte, "p-des": desempeno};
function abrir(id) {
  document.querySelectorAll(".pestanas button").forEach(b => b.classList.toggle("activa", b.dataset.panel === id));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("activo", p.id === id));
  DIBUJAR[id]();
  document.querySelectorAll(`#${id} .grafico`).forEach(g => { if (g.data) Plotly.Plots.resize(g); });
}
document.querySelectorAll(".pestanas button").forEach(b => b.addEventListener("click", () => abrir(b.dataset.panel)));
abrir(DIBUJAR[location.hash.slice(1)] ? location.hash.slice(1) : "p-proy");
</script>
</body>
</html>
"""

html = (PLANTILLA.replace("__DATOS__", json.dumps(datos, separators=(",", ":")))
        .replace("__PLOTLY__", get_plotlyjs()))
SALIDA.write_text(html, encoding="utf-8")
print(f"Guardado: {SALIDA}  ({SALIDA.stat().st_size / 1e6:.1f} MB)")
