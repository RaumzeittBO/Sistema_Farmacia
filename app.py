import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import time
import os

# --- 1. CONFIGURACIÓN Y ESTILO DE ALTO CONTRASTE ---
st.set_page_config(page_title="Angles Natural | Business", page_icon="🌿", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    .stApp { background-color: #f8fafc !important; }
    
    /* FORZAR TEXTO NEGRO EN CUERPO Y BLANCO EN SIDEBAR */
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span {
        color: #ffffff !important;
    }

    h1, h2, h3, h4, p, label, .stMarkdown, span {
        color: #000000 !important;
        background-color: transparent !important;
    }

    /* CONTENEDORES BLANCOS PUROS */
    div[data-testid="stForm"], .stMetric, .stDataFrame, .stTable {
        background-color: #ffffff !important;
        border-radius: 15px !important;
        padding: 25px !important;
        border: 2px solid #e2e8f0 !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08) !important;
    }

    /* BOTONES */
    .stButton>button {
        background: linear-gradient(135deg, #059669 0%, #064e3b 100%) !important;
        color: white !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        height: 3.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. BASE DE DATOS ---
def conectar():
    return sqlite3.connect('farmacia.db', detect_types=sqlite3.PARSE_DECLTYPES)

def inicializar_sistema():
    conn = conectar(); cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS productos (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, precio_costo REAL, precio_venta REAL, stock INTEGER, vencimiento TEXT)')
    cursor.execute('''CREATE TABLE IF NOT EXISTS historial_ventas 
                    (id INTEGER PRIMARY KEY AUTOINCREMENT, producto TEXT, cantidad INTEGER, 
                    precio_costo_unitario REAL, total_venta REAL, tipo_entrega TEXT, 
                    gasto_envio REAL, detalle_envio TEXT, fecha TEXT)''')
    cursor.execute('CREATE TABLE IF NOT EXISTS historial_eliminaciones (id INTEGER PRIMARY KEY AUTOINCREMENT, detalle TEXT, fecha TEXT)')
    conn.commit(); conn.close()

inicializar_sistema()

# --- 3. BARRA LATERAL ---
with st.sidebar:
    ruta_actual = os.path.dirname(__file__)
    ruta_logo = os.path.join(ruta_actual, "static", "logo.png")
    if os.path.exists(ruta_logo): st.image(ruta_logo, use_container_width=True)
    else: st.markdown("<h1 style='text-align: center;'>🌿</h1>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align: center;'>Angles Natural</h2>", unsafe_allow_html=True)
    st.divider()
    menu = st.radio("MENÚ PRINCIPAL", ["💰 Ventas", "📊 Cierre de Caja", "📈 Ganancias Mensuales", "📦 Inventario", "📝 Añadir Producto"])

# --- 4. SECCIONES ---

if menu == "📝 Añadir Producto":
    st.markdown("# 📝 Registrar Mercadería")
    with st.form("form_reg", clear_on_submit=True):
        nombre = st.text_input("Nombre del Producto")
        c1, c2 = st.columns(2)
        costo = c1.number_input("Precio Compra (Bs)", min_value=0.0)
        venta = c2.number_input("Precio Venta (Bs)", min_value=0.0)
        cantidad = c1.number_input("Stock Inicial", min_value=1, step=1)
        vence = c2.date_input("Vencimiento")
        if st.form_submit_button("💾 GUARDAR PRODUCTO"):
            if nombre:
                conn = conectar(); c = conn.cursor()
                c.execute("INSERT INTO productos (nombre, precio_costo, precio_venta, stock, vencimiento) VALUES (?,?,?,?,?)", (nombre, costo, venta, int(cantidad), str(vence)))
                conn.commit(); conn.close()
                st.balloons(); st.success("Producto Guardado")

elif menu == "💰 Ventas":
    st.markdown("# 💰 Registrar Venta")
    conn = conectar(); df_p = pd.read_sql_query("SELECT * FROM productos WHERE stock > 0", conn); conn.close()
    if df_p.empty: st.warning("No hay productos disponibles.")
    else:
        c_p, c_c = st.columns([3, 1])
        opc = {r['id']: f"{r['nombre']} | {r['precio_venta']} Bs" for _, r in df_p.iterrows()}
        id_s = c_p.selectbox("Seleccione Producto", options=list(opc.keys()), format_func=lambda x: opc[x])
        cant = c_c.number_input("Cantidad", min_value=1, step=1)
        
        tipo_e = st.radio("Tipo de Envío", ["Local", "La Paz (Lucio)", "Otra Ciudad (Flota)"], horizontal=True)
        g_e = 0.0; d_e = "Local"
        
        if tipo_e == "La Paz (Lucio)":
            cl1, cl2 = st.columns(2)
            pl = cl1.number_input("Pago Lucio (Bs)", min_value=0.0); pf = cl2.number_input("Flota (Bs)", min_value=0.0)
            g_e = pl + pf; d_e = f"Lucio: {pl} | Flota: {pf}"
        elif tipo_e == "Otra Ciudad (Flota)":
            cf1, cf2 = st.columns(2)
            mg = cf1.number_input("Monto Guía (Bs)", min_value=0.0); pg = cf2.selectbox("¿Paga aquí?", ["Si", "No"])
            g_e = mg if pg == "Si" else 0.0; d_e = st.text_input("Empresa de Flota")

        p_sel = df_p[df_p['id'] == id_s].iloc[0]
        total = float(p_sel['precio_venta'] * cant)
        st.markdown(f"## Total Venta: {total:.2f} Bs")
        
        if st.button("🚀 CONFIRMAR VENTA"):
            if cant <= p_sel['stock']:
                conn = conectar(); c = conn.cursor()
                c.execute("UPDATE productos SET stock = stock - ? WHERE id = ?", (int(cant), id_s))
                c.execute("INSERT INTO historial_ventas (producto, cantidad, precio_costo_unitario, total_venta, tipo_entrega, gasto_envio, detalle_envio, fecha) VALUES (?,?,?,?,?,?,?,?)",
                          (p_sel['nombre'], int(cant), p_sel['precio_costo'], total, tipo_e, g_e, d_e, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit(); conn.close(); st.snow(); st.success("Venta Exitosa"); time.sleep(1); st.rerun()

elif menu == "📊 Cierre de Caja":
    st.markdown("# 📊 Balance Diario")
    conn = conectar(); df_h = pd.read_sql_query("SELECT * FROM historial_ventas", conn); conn.close()
    if not df_h.empty:
        hoy = datetime.now().strftime("%Y-%m-%d")
        df_hoy = df_h[df_h['fecha'].str.contains(hoy)]
        
        t_v = df_hoy['total_venta'].sum(); t_g = df_hoy['gasto_envio'].sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Ingresos Hoy", f"{t_v:.2f} Bs")
        c2.metric("Gastos Hoy", f"-{t_g:.2f} Bs")
        c3.metric("NETO EN CAJA", f"{t_v - t_g:.2f} Bs")
        st.dataframe(df_hoy, use_container_width=True, hide_index=True)
        
        st.divider()
        st.subheader("❌ Anular Venta")
        idx = st.selectbox("Venta a anular", df_hoy.index, format_func=lambda x: f"{df_hoy.iloc[x]['producto']} ({df_hoy.iloc[x]['total_venta']} Bs)")
        if st.button("BORRAR VENTA Y RESTAURAR STOCK"):
            v = df_hoy.iloc[idx]
            conn = conectar(); c = conn.cursor()
            c.execute("UPDATE productos SET stock = stock + ? WHERE nombre = ?", (int(v['cantidad']), v['producto']))
            c.execute("DELETE FROM historial_ventas WHERE id = ?", (int(v['id']),))
            conn.commit(); conn.close(); st.rerun()
    else: st.info("Sin ventas hoy.")

elif menu == "📈 Ganancias Mensuales":
    st.markdown("# 📈 Reporte de Ganancias Mensuales")
    conn = conectar(); df_h = pd.read_sql_query("SELECT * FROM historial_ventas", conn); conn.close()
    
    if not df_h.empty:
        df_h['fecha_dt'] = pd.to_datetime(df_h['fecha'])
        df_h['Mes'] = df_h['fecha_dt'].dt.month_name()
        df_h['Año'] = df_h['fecha_dt'].dt.year

        # Filtro de Mes y Año
        c1, c2 = st.columns(2)
        mes_sel = c1.selectbox("Seleccione el Mes", df_h['Mes'].unique())
        año_sel = c2.selectbox("Seleccione el Año", df_h['Año'].unique())
        
        df_f = df_h[(df_h['Mes'] == mes_sel) & (df_h['Año'] == año_sel)]
        
        # Ganancia Neta = (Venta - Costo) * Cantidad
        df_f['ganancia_neta'] = df_f['total_venta'] - (df_f['precio_costo_unitario'] * df_f['cantidad'])
        
        col1, col2 = st.columns(2)
        col1.metric(f"Ganancia Neta {mes_sel}", f"{df_f['ganancia_neta'].sum():.2f} Bs")
        col2.metric(f"Efectivo Total {mes_sel}", f"{df_f['total_venta'].sum():.2f} Bs")
        
        st.dataframe(df_f[['fecha', 'producto', 'total_venta', 'ganancia_neta', 'tipo_entrega']], use_container_width=True, hide_index=True)
    else: st.info("Sin datos para reportes.")

elif menu == "📦 Inventario":
    st.markdown("# 📦 Control de Stock")
    conn = conectar(); df = pd.read_sql_query("SELECT * FROM productos", conn); conn.close()
    st.dataframe(df, use_container_width=True, hide_index=True)