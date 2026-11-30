"""Interfaz de la proyección del costo de energía (Trabajo BI-ML 2026-1).

Se abre con doble clic en "abrir_interfaz.bat", o desde esta carpeta con:

    streamlit run app_proyeccion.py

Lee las salidas del notebook "Trabajo BI-ML.ipynb" (carpeta datos). No reentrena nada: muestra las
proyecciones que el modelo de cada horizonte hizo en 2018, cada una con la información que se conocía
en su momento.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA = Path(__file__).resolve().parent.parent / "datos"
ZONA = "Europe/Madrid"
H_TODOS = list(range(1, 10))

# Paleta UdeC, la misma del notebook
MODELO, GREY, ORANGE, TEAL = "#257de0", "#a0a0a0", "#e69b0a", "#00a896"   # azul medio para XGBoost
METODOS = {"xgboost": "XGBoost", "regla": "Mercado diario + desvío de ahora",
           "mercado_diario": "Mercado diario", "persistencia": "Persistencia"}
COLOR = {"xgboost": MODELO, "regla": TEAL, "mercado_diario": ORANGE, "persistencia": GREY}
TRAZO = {"xgboost": "solid", "regla": "dash", "mercado_diario": "dot", "persistencia": "dashdot"}


def num(valor, decimales=1):
    # 1234.56 -> "1.234,6": formato numérico en español
    return f"{valor:,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def euros(valor):
    return f"{num(valor, 0)} €"


def sin_zona(indice):
    # Plotly no maneja zonas horarias: se grafica la hora local de España.
    return pd.DatetimeIndex(indice).tz_localize(None)


@st.cache_data
def cargar():
    proy = pd.read_csv(CARPETA / "proyecciones_2018.csv")
    for col in ("origen", "objetivo"):
        proy[col] = pd.to_datetime(proy[col], utc=True).dt.tz_convert(ZONA)
    proy = proy[proy.groupby("origen")["h"].transform("size") == len(H_TODOS)]     # solo proyecciones completas
    resumen = json.loads((CARPETA / "resumen_modelos.json").read_text(encoding="utf-8"))
    precio = proy[proy["h"] == 1].set_index("objetivo")["precio_real"].sort_index()  # precio real de cada hora
    return proy, resumen, precio


def grafico_lineas(series, alto=380, banda=None):
    # series: lista de (nombre, serie, color, trazo, ancho). banda: (inferior, superior).
    fig = go.Figure()
    if banda is not None:
        inferior, superior = banda
        x = sin_zona(inferior.index)
        fig.add_trace(go.Scatter(x=list(x) + list(x[::-1]), y=list(superior) + list(inferior[::-1]),
                                 fill="toself", fillcolor="rgba(37, 125, 224, 0.16)", line=dict(width=0),
                                 name="Rango del 80 %", hoverinfo="skip"))
    for nombre, serie, color, trazo, ancho in series:
        fig.add_trace(go.Scatter(x=sin_zona(serie.index), y=serie.round(2), name=nombre, mode="lines",
                                 line=dict(color=color, dash=trazo, width=ancho)))
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="€/MWh",
                      hovermode="x unified", plot_bgcolor="white", separators=",.",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_yaxes(gridcolor="#e8e8e8")
    return fig


def mostrar_proyeccion(proy, resumen, precio, fecha, hora, horas, mw, comparar, mostrar_real):
    origenes = proy["origen"].drop_duplicates()
    candidatos = origenes[(origenes.dt.date == fecha) & (origenes.dt.hour == hora)]
    if candidatos.empty:
        st.warning("No hay una proyección completa para esa fecha y hora. Puede ser una hora que no existe por el "
                   "cambio de hora, o una de las últimas horas de 2018, cuyas horas siguientes ya son de 2019.")
        return
    t = candidatos.iloc[0]
    tabla = proy[(proy["origen"] == t) & (proy["h"] <= horas)].set_index("objetivo").sort_index()
    escala = mw / resumen["mw_medio"]
    consumo = tabla["consumo_mw"] * escala
    costo = consumo * tabla["xgboost"]
    costo_real = consumo * tabla["precio_real"]
    inferior_total, superior_total = costo.sum() + np.array(resumen["rangos_total_10mw"][str(horas)]) * escala

    st.subheader(f"Al terminar la hora {t:%H:%M} del {t:%d/%m/%Y}")
    c1, c2, c3, c4 = st.columns(4)
    plazo = "1 hora" if horas == 1 else f"{horas} horas"
    c1.metric(f"Costo proyectado, {plazo}", euros(costo.sum()), border=True)
    c2.metric("Rango del 80 %", f"{euros(inferior_total)} a {euros(superior_total)}", border=True)
    if mostrar_real:
        diferencia = costo_real.sum() - costo.sum()
        c3.metric("Costo real", euros(costo_real.sum()),
                  f"{'+' if diferencia >= 0 else '-'}{euros(abs(diferencia))} frente a lo proyectado",
                  delta_color="off", border=True)
    else:
        c3.metric("Precio medio proyectado", f"{num(tabla['xgboost'].mean())} €/MWh", border=True)
    hora_cara = tabla["xgboost"].idxmax()
    c4.metric("Hora más cara proyectada", f"{hora_cara:%H:%M}", f"{num(tabla.loc[hora_cara, 'xgboost'])} €/MWh",
              delta_color="off", border=True)

    # Alerta de horas caras: comparación con el percentil 90 de los últimos 30 días, conocido en t
    historia = precio[(precio.index <= t) & (precio.index > t - pd.Timedelta(days=30))]
    umbral = historia.quantile(0.9)
    caras = tabla.index[tabla["xgboost"] > umbral]
    if len(caras):
        st.warning(f"Horas caras: {', '.join(f'{h:%H:%M}' for h in caras)}. Su precio proyectado supera "
                   f"{num(umbral)} €/MWh, el percentil 90 de los últimos 30 días.")
    else:
        inicio = "La próxima hora no supera" if horas == 1 else f"Ninguna de las próximas {horas} horas supera"
        st.info(f"{inicio} {num(umbral)} €/MWh, el percentil 90 de los últimos 30 días.")

    antes = precio[(precio.index > t - pd.Timedelta(hours=24)) & (precio.index <= t)]
    series = [("Precio real conocido", antes, "black", "solid", 2)]
    series += [(METODOS[m], tabla[m], COLOR[m], TRAZO[m], 1.6) for m in comparar]
    series.append(("Proyección (XGBoost)", tabla["xgboost"], MODELO, "solid", 3))
    if mostrar_real:
        series.append(("Precio real, conocido después", tabla["precio_real"], "black", "dash", 2))
    st.plotly_chart(grafico_lineas(series, banda=(tabla["inferior"], tabla["superior"])))

    detalle = pd.DataFrame({
        "Hora": tabla.index.strftime("%H:%M"),
        "Precio proyectado (€/MWh)": [num(v) for v in tabla["xgboost"]],
        "Rango del 80 % (€/MWh)": [f"{num(a)} a {num(b)}" for a, b in zip(tabla["inferior"], tabla["superior"])],
        "Consumo (MW)": [num(v) for v in consumo],
        "Costo proyectado (€)": [euros(v) for v in costo],
    })
    if mostrar_real:
        detalle["Precio real (€/MWh)"] = [num(v) for v in tabla["precio_real"]]
        detalle["Costo real (€)"] = [euros(v) for v in costo_real]
    st.dataframe(detalle, hide_index=True)


def mostrar_horizonte(proy):
    col_h, col_semana = st.columns([2, 1])
    h = col_h.select_slider("Horizonte: con cuántas horas de anticipación se pronosticó", options=H_TODOS, value=1,
                            format_func=lambda x: f"{x} h")
    inicio = col_semana.date_input("Semana desde", value=pd.Timestamp("2018-02-05").date(),
                                   min_value=pd.Timestamp("2018-01-01").date(), max_value=pd.Timestamp("2018-12-24").date(),
                                   format="DD/MM/YYYY")
    datos_h = proy[proy["h"] == h].set_index("objetivo").sort_index()
    desde = pd.Timestamp(inicio).tz_localize(ZONA)
    semana = datos_h[(datos_h.index >= desde) & (datos_h.index < desde + pd.Timedelta(days=7))]

    for col, m in zip(st.columns(3), ["xgboost", "regla", "mercado_diario"]):
        col.metric(f"MAE de la semana: {METODOS[m]}", f"{num((semana[m] - semana['precio_real']).abs().mean(), 2)} €/MWh",
                   border=True)
    series = [("Precio real", semana["precio_real"], "black", "solid", 2),
              (METODOS["regla"], semana["regla"], TEAL, "dash", 1.4),
              (f"XGBoost, {h} h antes", semana["xgboost"], MODELO, "solid", 2)]
    st.plotly_chart(grafico_lineas(series, alto=420, banda=(semana["inferior"], semana["superior"])))

    st.markdown(f"**Todo 2018, horizonte {h} h: predicho contra real**")
    fig = go.Figure(go.Scattergl(x=datos_h["xgboost"], y=datos_h["precio_real"], mode="markers",
                                 marker=dict(color=MODELO, size=3, opacity=0.25), name="hora",
                                 hovertemplate="predicho %{x:.1f} · real %{y:.1f} €/MWh<extra></extra>"))
    valores = datos_h[["xgboost", "precio_real"]]
    limite = [float(valores.min().min()) - 2, float(valores.max().max()) + 2]
    fig.add_trace(go.Scatter(x=limite, y=limite, mode="lines", line=dict(color=ORANGE, width=1.5), name="predicción perfecta"))
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", separators=",.",
                      xaxis_title="precio predicho por XGBoost (€/MWh)", yaxis_title="precio real (€/MWh)", showlegend=False)
    fig.update_xaxes(gridcolor="#e8e8e8")
    fig.update_yaxes(gridcolor="#e8e8e8")
    st.plotly_chart(fig)


def mostrar_desempeno(proy):
    mae = pd.DataFrame({m: proy.assign(e=(proy[m] - proy["precio_real"]).abs()).groupby("h")["e"].mean()
                        for m in METODOS})
    dentro = proy["precio_real"].between(proy["inferior"], proy["superior"])
    cobertura = 100 * dentro.groupby(proy["h"]).mean()

    st.markdown("**Error del precio según el horizonte (MAE, €/MWh)**")
    fig = go.Figure()
    for m, nombre in METODOS.items():
        fig.add_trace(go.Scatter(x=[f"{h} h" for h in mae.index], y=mae[m].round(2), name=nombre, mode="lines+markers",
                                 line=dict(color=COLOR[m], dash=TRAZO[m], width=3 if m == "xgboost" else 2)))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", xaxis=dict(type="category"), yaxis_title="MAE (€/MWh)",
                      hovermode="x unified", separators=",.", legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_yaxes(gridcolor="#e8e8e8", rangemode="tozero")
    st.plotly_chart(fig)

    tabla = pd.DataFrame({nombre: [num(v, 2) for v in mae[m]] for m, nombre in METODOS.items()},
                         index=[f"{h} h" for h in mae.index])
    tabla["Cobertura del rango del 80 %"] = [f"{num(v)} %" for v in cobertura]
    st.dataframe(tabla)
    st.caption("La cobertura es el porcentaje de horas de 2018 en que el precio real cayó dentro del rango del 80 %. "
               "Si el rango es honesto, debería ser cercana al 80 %; no es una garantía.")


# Si el archivo se ejecuta directo ("python app_proyeccion.py"), se relanza con Streamlit
if __name__ == "__main__":
    from streamlit import runtime
    if not runtime.exists():
        import sys
        from streamlit.web import cli
        sys.argv = ["streamlit", "run", str(Path(__file__).resolve())]
        sys.exit(cli.main())

st.set_page_config(page_title="Proyección del costo de energía", layout="wide")
proy, resumen, precio = cargar()
origenes = proy["origen"].drop_duplicates()

st.title("Proyección del costo de energía de las próximas horas")
st.caption("Trabajo BI-ML 2026-1 · Un comprador a precio horario en España. Son las proyecciones "
           "de 2018, el año de prueba: cada una usa solo lo que se conocía al terminar la hora desde la que se proyecta.")

with st.sidebar:
    st.header("Proyección")
    fecha = st.date_input("Fecha", value=pd.Timestamp("2018-11-20").date(),
                          min_value=origenes.min().date(), max_value=origenes.max().date(), format="DD/MM/YYYY")
    hora = st.selectbox("Al terminar la hora", list(range(24)), index=7, format_func=lambda x: f"{x:02d}:00")
    horas = st.select_slider("Horas a proyectar", options=H_TODOS, value=9)
    mw = st.number_input("Consumo medio (MW)", min_value=0.1, max_value=2000.0, value=float(resumen["mw_medio"]), step=1.0)
    comparar = st.multiselect("Comparar con", ["regla", "mercado_diario", "persistencia"], default=["mercado_diario"],
                              format_func=METODOS.get)
    mostrar_real = st.checkbox("Mostrar lo que realmente ocurrió", value=True,
                               help="En el uso real se sabría recién 9 horas después.")
    st.caption("El consumo tiene la forma horaria de la demanda nacional. El rango del 80 % sale de los errores "
               "del modelo en la validación de 2017.")

pestana_proy, pestana_h, pestana_2018 = st.tabs(["Proyección", "Predicción vs. real por horizonte", "Desempeño en 2018"])
with pestana_proy:
    mostrar_proyeccion(proy, resumen, precio, fecha, hora, horas, mw, comparar, mostrar_real)
with pestana_h:
    mostrar_horizonte(proy)
with pestana_2018:
    mostrar_desempeno(proy)
