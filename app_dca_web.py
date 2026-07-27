import streamlit as st

# Configuración de la página (Modo oscuro por defecto y responsive)
st.set_page_config(page_title="Calculadora DCA Ultra Pro", page_icon="📊", layout="centered")

# Estilos visuales personalizados para asemejar el diseño oscuro y naranja
st.markdown("""
<style>
.main { background-color: #121824; color: #ffffff; }
div[data-testid="stMetricValue"] { color: #f59e0b !important; }
.stButton>button { background-color: #d97706 !important; color: #000000 !important; font-weight: bold; width: 100%; }
.stButton>button:hover { background-color: #b45309 !important; }
</style>
""", unsafe_allow_html=True)

st.title("📊 Calculadora DCA Ultra Pro")

# SELECCIÓN DE MODO
st.info("🔹 Modo 2: Por Riesgo Exacto ($ a Perder)")

# 1. CONFIGURACIÓN GENERAL
st.header("1. Configuración General")
col1, col2, col3 = st.columns(3)
with col1:
    target_loss = st.number_input("Pérdida Máxima Deseada ($)", min_value=0.1, value=5.0, step=0.5)
with col2:
    leverage = st.number_input("Apalancamiento (x)", min_value=1, value=20, step=1)
with col3:
    fee_rate_pct = st.number_input("Comisión Exchange %", min_value=0.0, value=0.06, step=0.01) / 100.0

# 2. GATILLOS Y ESTRATEGIA
st.header("2. Gatillos y Estrategia")
col_g1, col_g2 = st.columns(2)
with col_g1:
    trigger_count = st.selectbox("Cantidad de Gatillos", [1, 2, 3, 4, 5], index=2)
with col_g2:
    strategy = st.selectbox("Estrategia de Multiplicador",
        ["Martingala 2.0x (Agresivo)", "Multiplicador 1.5x (Moderado)", "Partes Iguales (Conservador)"])

# Campos dinámicos de precios
st.subheader("Precios de Entrada para los Gatillos")
defaults = [60.0, 62.0, 64.0, 66.0, 68.0]
prices = []

# Crear columnas dinámicas según la cantidad de gatillos seleccionados
cols_prices = st.columns(trigger_count)
for i in range(trigger_count):
    with cols_prices[i]:
        default_val = defaults[i] if i < len(defaults) else (60.0 + i * 2.0)
        p = st.number_input(
            f"Precio G{i+1}",
            min_value=0.00001,
            value=default_val,
            step=0.00001,
            format="%.5f",
            key=f"p_{i}",
        )
        prices.append(p)

# 3. RIESGO Y STOP LOSS
st.header("3. Riesgo y Stop Loss")
col_sl1, col_sl2 = st.columns(2)
with col_sl1:
    direction = st.selectbox("Dirección del Trade", ["SHORT (Venta)", "LONG (Compra)"])
with col_sl2:
    sl_price = st.number_input(
        "Precio Stop Loss (SL)",
        min_value=0.00001,
        value=65.0,
        step=0.00001,
        format="%.5f",
    )

# --- CÁLCULOS MATEMÁTICOS ---
try:
    weights = []
    current_weight = 1.0
    for i in range(trigger_count):
        weights.append(current_weight)
        if "Martingala 2.0x" in strategy:
            current_weight *= 2.0
        elif "Multiplicador 1.5x" in strategy:
            current_weight *= 1.5
        else:
            current_weight = 1.0

    total_w = sum(weights)
    sum_q_factor = sum(w / p for w, p in zip(weights, prices))

    if sum_q_factor > 0:
        avg_price = total_w / sum_q_factor

        if "SHORT" in direction:
            price_loss_factor = sum_q_factor * (sl_price - avg_price)
        else:
            price_loss_factor = sum_q_factor * (avg_price - sl_price)

        fee_factor = (total_w + sum_q_factor * sl_price) * fee_rate_pct
        total_loss_factor = price_loss_factor + fee_factor

        if total_loss_factor > 0:
            x = target_loss / total_loss_factor
            total_notional = total_w * x
            total_margin = total_notional / leverage
            total_coins = sum_q_factor * x
            total_fees = (total_w * x + sum_q_factor * x * sl_price) * fee_rate_pct

            # 4. RESULTADOS FINALES
            st.header("4. Resultados Finales")
            st.metric(label="PRECIO PROMEDIO FINAL", value=f"${avg_price:.5f}")

            # Márgenes Individuales
            st.subheader("Margen por Entrada (USDT)")
            cols_margins = st.columns(trigger_count)
            for i in range(trigger_count):
                with cols_margins[i]:
                    item_margin = (weights[i] * x) / leverage
                    st.metric(label=f"G{i+1} Margen", value=f"${item_margin:.5f}")

            # Totales Acumulados
            st.subheader("Totales Acumulados")
            st.write(f"**Total Monedas:** {total_coins:.5f} Q")
            st.write(f"**Costo Total (Margen):** ${total_margin:.5f} USDT")
            st.write(f"**Total Nocional:** ${total_notional:.5f} USD")

            # Banner de Pérdida
            st.error(f"🚨 **PÉRDIDA MÁXIMA TOTAL: -${target_loss:.5f}**")
            st.caption(f"El exchange descontará aprox. ${total_fees:.5f} USD en comisiones.")
        else:
            st.warning("⚠️ Los parámetros ingresados no generan un riesgo válido (revisá el SL).")
except ZeroDivisionError:
    pass
