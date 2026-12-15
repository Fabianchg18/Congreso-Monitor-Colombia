import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
st.set_page_config(page_title='Monitor legislativo',layout='wide')
st.title('Monitor legislativo · Colombia')
st.caption('Transcripción automática. Las alertas no certifican decisiones ni votaciones.')
DB=Path(__file__).resolve().parent/'monitor.db'
@st.fragment(run_every=10)
def panel():
    if not DB.exists():
        st.info('Inicie monitor.py para recibir transcripciones.');return
    with sqlite3.connect(DB) as c:
        df=pd.read_sql_query('SELECT * FROM segmentos ORDER BY id DESC',c)
    if df.empty:st.info('Esperando audio transcrito.');return
    df['fecha']=pd.to_datetime(df.fecha,utc=True).dt.tz_convert('America/Bogota').dt.strftime('%Y-%m-%d %H:%M:%S')
    a,b=st.tabs(['Transmisiones','Alertas por verificar'])
    with a:
        cols=st.columns(2)
        for col,sala in zip(cols,['Senado','Cámara']):
            with col:
                st.subheader(sala)
                for r in df[df.sala==sala].head(30).itertuples():
                    st.caption(r.fecha);st.write(r.texto)
    with b:st.dataframe(df[df.alerta!=''],hide_index=True)
    st.download_button('Exportar relatoría CSV',df.to_csv(index=False).encode('utf-8-sig'),'relatoria.csv','text/csv')
panel()
