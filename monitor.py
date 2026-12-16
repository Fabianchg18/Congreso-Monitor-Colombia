import streamlit as st
import pandas as pd
import sqlite3
import subprocess
import sys
import os
import signal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "monitor.db"
LOG = ROOT / "monitor.log"

st.set_page_config(
    page_title="Monitor legislativo Colombia",
    layout="wide",
    page_icon="🏛️"
)

@st.cache_resource
def estado():
    return {"proceso": None}

motor = estado()

st.title("🏛️ Monitor legislativo · Colombia")
st.caption("Seguimiento automático de Senado y Cámara de Representantes")

activo = (
    motor["proceso"] is not None
    and motor["proceso"].poll() is None
)

with st.sidebar:
    st.header("Panel de control")

    if activo:
        st.success("Monitor en ejecución")
    else:
        st.warning("Monitor detenido")

    if st.button("▶ Iniciar monitoreo", disabled=activo):
        with open(LOG, "a", encoding="utf-8") as archivo:
            motor["proceso"] = subprocess.Popen(
                [sys.executable, "-u", str(ROOT / "monitor.py")],
                cwd=str(ROOT),
                stdout=archivo,
                stderr=subprocess.STDOUT,
                start_new_session=True
            )
        st.rerun()

    if st.button("⏹ Detener monitoreo", disabled=not activo):
        os.killpg(motor["proceso"].pid, signal.SIGTERM)
        motor["proceso"] = None
        st.rerun()

    st.caption("Actualización cada 10 segundos")

    st.warning(
        "Las transcripciones y alertas requieren "
        "verificación oficial."
    )

@st.fragment(run_every=10)
def panel():

    df = pd.DataFrame(
        columns=["id", "sala", "fecha", "texto", "alerta"]
    )

    if DB.exists():
        try:
            with sqlite3.connect(DB, timeout=10) as c:
                df = pd.read_sql_query(
                    "SELECT * FROM segmentos ORDER BY id DESC",
                    c
                )
        except Exception as e:
            st.warning(str(e))

    if not df.empty:
        df["fecha"] = (
            pd.to_datetime(df.fecha, utc=True)
            .dt.tz_convert("America/Bogota")
            .dt.strftime("%Y-%m-%d %H:%M:%S")
        )

    alertas = df[df.alerta.fillna("") != ""]

    m1, m2, m3 = st.columns(3)

    m1.metric("Segmentos Senado", len(df[df.sala == "Senado"]))
    m2.metric("Segmentos Cámara", len(df[df.sala == "Cámara"]))
    m3.metric("Alertas legislativas", len(alertas))

    a, b, c, d = st.tabs([
        "🔴 En vivo",
        "📋 Alertas legislativas",
        "📄 Relatoría",
        "⚙️ Diagnóstico"
    ])

    with a:
        izquierda, derecha = st.columns(2)

        with izquierda:
            st.subheader("Senado de la República")
            st.video("https://www.youtube.com/watch?v=-0-BSg9SWhc")

            datos = df[df.sala == "Senado"]

            if datos.empty:
                st.info("Esperando transcripción del Senado")

            for r in datos.head(30).itertuples():
                st.caption(r.fecha)
                st.write(r.texto)
                st.divider()

        with derecha:
            st.subheader("Cámara de Representantes")
            st.video("https://www.youtube.com/watch?v=vsSq5sKu-qA")

            datos = df[df.sala == "Cámara"]

            if datos.empty:
                st.info("Esperando transcripción de Cámara")

            for r in datos.head(30).itertuples():
                st.caption(r.fecha)
                st.write(r.texto)
                st.divider()

    with b:
        st.subheader("Artículos, proposiciones y votaciones")
        st.caption("Referencias detectadas automáticamente, por verificar.")
        st.dataframe(alertas, hide_index=True)

    with c:
        st.subheader("Relatoría legislativa")
        st.dataframe(df, hide_index=True)

        st.download_button(
            "Descargar relatoría CSV",
            df.to_csv(index=False).encode("utf-8-sig"),
            "relatoria.csv",
            "text/csv"
        )

    with d:
        st.subheader("Registro del motor de transcripción")

        proceso = motor["proceso"]

        if proceso is not None:
            st.write("Código de salida:", proceso.poll())

        if LOG.exists():
            st.code(
                LOG.read_text(
                    encoding="utf-8",
                    errors="replace"
                )[-12000:]
            )
        else:
            st.info("Todavía no hay registros.")

panel()
