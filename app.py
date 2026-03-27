import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Configuración de la página
st.set_page_config(page_title="Simulación de Inventarios Monte Carlo", layout="wide")

st.title("🛒 Simulación Monte Carlo: Supermercado Inteligente")
st.markdown("Análisis de políticas de inventario para producto de alta rotación bajo incertidumbre de demanda.")

# --- BARRA LATERAL: PARÁMETROS DE ENTRADA ---
st.sidebar.header("⚙️ Parámetros del Modelo")

# Costos y Precios
st.sidebar.subheader("Parámetros Económicos (Bs)")
costo_compra = st.sidebar.number_input("Precio de compra al proveedor", value=24.0, step=1.0) # [cite: 120, 153]
precio_venta = st.sidebar.number_input("Precio de venta", value=33.0, step=1.0) # [cite: 120, 154]
valor_rescate = st.sidebar.number_input("Valor de rescate (Sobrantes)", value=18.0, step=1.0) # [cite: 120, 155]
costo_faltante = st.sidebar.number_input("Costo de penalización (Faltantes)", value=6.0, step=1.0) # [cite: 120, 156]

# Parámetros de Simulación
st.sidebar.subheader("Parámetros de Simulación")
dias_simulacion = st.sidebar.number_input("Número de días a simular", min_value=30, value=365, step=30) # [cite: 139, 157]
semilla = st.sidebar.number_input("Semilla aleatoria", value=42, step=1) # [cite: 167]
politicas_str = st.sidebar.text_input("Políticas de Inventario a evaluar (separadas por coma)", "50, 60, 70, 80, 90") # [cite: 121, 158]
politicas_inventario = [int(x.strip()) for x in politicas_str.split(",")]

# Distribución de la Demanda
st.sidebar.subheader("Distribución de Demanda") # [cite: 119, 152]
demanda_default = {40: 0.10, 50: 0.20, 60: 0.30, 70: 0.25, 80: 0.10, 90: 0.05}
demanda_df = pd.DataFrame(list(demanda_default.items()), columns=['Demanda', 'Probabilidad'])
demanda_editada = st.sidebar.data_editor(demanda_df, num_rows="dynamic", hide_index=True)

# Validación de probabilidades
if not np.isclose(demanda_editada['Probabilidad'].sum(), 1.0):
    st.sidebar.error("⚠️ La suma de las probabilidades debe ser exactamente 1.0")
    st.stop()

demandas = demanda_editada['Demanda'].values
probabilidades = demanda_editada['Probabilidad'].values

# --- LÓGICA DE CÁLCULO TEÓRICO ---
def calcular_utilidad_teorica(Q):
    utilidad_esperada = 0
    para_tabla = []
    for D, P in zip(demandas, probabilidades):
        ventas = min(D, Q)
        sobrante = max(0, Q - D)
        faltante = max(0, D - Q)
        
        ingreso = ventas * precio_venta
        costo = Q * costo_compra
        ingreso_rescate = sobrante * valor_rescate
        penalizacion = faltante * costo_faltante
        
        utilidad = ingreso - costo + ingreso_rescate - penalizacion # [cite: 135, 136, 137]
        utilidad_esperada += utilidad * P
        para_tabla.append({"Demanda": D, "Probabilidad": P, "Utilidad": utilidad})
    return utilidad_esperada, para_tabla # [cite: 138]

# --- LÓGICA DE SIMULACIÓN MONTE CARLO ---
def ejecutar_simulacion(Q, dias, seed):
    np.random.seed(seed)
    demanda_simulada = np.random.choice(demandas, size=dias, p=probabilidades)
    
    resultados = []
    for dia, D in enumerate(demanda_simulada, 1):
        ventas = min(D, Q)
        sobrante = max(0, Q - D)
        faltante = max(0, D - Q)
        
        ingreso = ventas * precio_venta
        costo = Q * costo_compra
        ingreso_rescate = sobrante * valor_rescate
        penalizacion = faltante * costo_faltante
        
        utilidad = ingreso - costo + ingreso_rescate - penalizacion
        
        resultados.append({
            "Día": dia,
            "Demanda": D,
            "Inventario Inicial": Q,
            "Ventas": ventas,
            "Sobrante": sobrante,
            "Faltante": faltante,
            "Utilidad Diaria": utilidad
        })
    return pd.DataFrame(resultados)

# --- EJECUCIÓN ---
st.header("📊 Resultados del Análisis")

resultados_resumen = []
dict_simulaciones = {}

for Q in politicas_inventario:
    # Teórico
    utilidad_teorica, _ = calcular_utilidad_teorica(Q)
    
    # Simulación
    df_sim = ejecutar_simulacion(Q, dias_simulacion, semilla)
    dict_simulaciones[Q] = df_sim
    
    utilidad_total = df_sim['Utilidad Diaria'].sum()
    utilidad_promedio = df_sim['Utilidad Diaria'].mean()
    freq_quiebre = (df_sim['Faltante'] > 0).mean() * 100
    freq_excedente = (df_sim['Sobrante'] > 0).mean() * 100
    promedio_sobrante = df_sim['Sobrante'].mean()
    promedio_faltante = df_sim['Faltante'].mean()
    
    resultados_resumen.append({
        "Política (Q)": Q,
        "Utilidad Esperada Teórica (Bs)": utilidad_teorica,
        "Utilidad Promedio Simulada (Bs)": utilidad_promedio, # [cite: 142]
        "Utilidad Total Simulada (Bs)": utilidad_total, # [cite: 141]
        "% Días con Faltante": freq_quiebre, # [cite: 143]
        "% Días con Excedente": freq_excedente, # [cite: 144]
        "Promedio Sobrante": promedio_sobrante, # [cite: 145]
        "Promedio Faltante": promedio_faltante # [cite: 146]
    })

df_resumen = pd.DataFrame(resultados_resumen)
mejor_politica = df_resumen.loc[df_resumen["Utilidad Promedio Simulada (Bs)"].idxmax()] # [cite: 161]

# --- MOSTRAR TABLA COMPARATIVA ---
st.subheader("Tabla Comparativa de Políticas") # [cite: 160]
st.dataframe(df_resumen.style.highlight_max(subset=["Utilidad Promedio Simulada (Bs)"], color="lightgreen"))

# --- VISUALIZACIONES ---
tab1, tab2, tab3 = st.tabs(["Utilidad Promedio", "Frecuencia de Faltantes", "Evolución Diaria"]) # [cite: 163]

with tab1:
    st.subheader("Utilidad Promedio por Política") # [cite: 164]
    fig1 = px.bar(df_resumen, x="Política (Q)", y="Utilidad Promedio Simulada (Bs)", 
                  text_auto='.2f', color="Política (Q)",
                  title="Comparación de Rentabilidad Media")
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
    st.subheader("Frecuencia de Quiebre de Stock (%)") # [cite: 165]
    fig2 = px.bar(df_resumen, x="Política (Q)", y="% Días con Faltante", 
                  text_auto='.1f', color="% Días con Faltante", color_continuous_scale="Reds",
                  title="Riesgo de Desabastecimiento por Política")
    st.plotly_chart(fig2, use_container_width=True)

with tab3:
    st.subheader("Evolución Diaria para una Política") # [cite: 166]
    pol_seleccionada = st.selectbox("Seleccione la política a visualizar:", politicas_inventario)
    df_plot = dict_simulaciones[pol_seleccionada].head(100) # Mostrar primeros 100 días para no saturar gráfico
    
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=df_plot['Día'], y=df_plot['Demanda'], mode='lines', name='Demanda Real', line=dict(color='orange')))
    fig3.add_trace(go.Scatter(x=df_plot['Día'], y=[pol_seleccionada]*len(df_plot), mode='lines', name='Inventario Inicial (Q)', line=dict(color='blue', dash='dash')))
    fig3.update_layout(title=f"Comportamiento de la Demanda vs Inventario (Q={pol_seleccionada}) - Primeros 100 días", xaxis_title="Día", yaxis_title="Unidades")
    st.plotly_chart(fig3, use_container_width=True)

# --- CONCLUSIÓN AUTOMÁTICA GERENCIAL ---
st.divider()
st.header("📝 Interpretación Gerencial Automática") # [cite: 168]

st.markdown(f"""
**Decisión Recomendada:** Basado en la simulación de {dias_simulacion} días, la mejor política es **pedir {int(mejor_politica['Política (Q)'])} packs diarios**. 

**Justificación Técnica:** # [cite: 169]
* Esta política maximiza la utilidad promedio diaria alcanzando **Bs {mejor_politica['Utilidad Promedio Simulada (Bs)']:.2f}**.
* El riesgo asociado (sacrificio) con esta política implica que existirá un quiebre de stock en el **{mejor_politica['% Días con Faltante']:.1f}%** de los días, y generará un excedente de inventario en el **{mejor_politica['% Días con Excedente']:.1f}%** de los días[cite: 170]. 
* Las políticas con menor volumen (ej. Q=50) reducen el capital inmovilizado y casi eliminan el excedente, pero sufren fuertes penalizaciones debido a la pérdida de ventas e insatisfacción del cliente. Por otro lado, un exceso de stock (ej. Q=90) erosiona el margen de ganancia debido al alto volumen de productos que deben liquidarse al valor de rescate de Bs {valor_rescate}.
""")