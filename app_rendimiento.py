import streamlit as st
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import concurrent.futures
import math
import multiprocessing

# Configuración de la interfaz
st.set_page_config(page_title="Monitor de Procesamiento Paralelo", layout="wide", page_icon="⚙️")

# ==========================================
# TAREA INTENSIVA (CPU BOUND)
# ==========================================
def is_prime(n):
    """Verifica si un número es primo."""
    if n < 2: return False
    for i in range(2, int(math.sqrt(n)) + 1):
        if n % i == 0: return False
    return True

def calculate_primes_chunk(args):
    """Calcula la cantidad de primos en un rango específico."""
    start, end = args
    count = 0
    for i in range(start, end):
        if is_prime(i):
            count += 1
    return count

# ==========================================
# LÓGICA DE EJECUCIÓN
# ==========================================
def run_sequential(limit):
    """Ejecución secuencial en un solo hilo."""
    start_time = time.time()
    calculate_primes_chunk((1, limit))
    return time.time() - start_time

def run_parallel(limit, num_workers):
    """Ejecución paralela dividiendo la carga entre N trabajadores."""
    chunk_size = limit // num_workers
    ranges = [(i * chunk_size, (i + 1) * chunk_size if i != num_workers - 1 else limit) for i in range(num_workers)]
    
    start_time = time.time()
    # Usamos ProcessPoolExecutor para eludir el GIL de Python y usar múltiples núcleos reales
    with concurrent.futures.ProcessPoolExecutor(max_workers=num_workers) as executor:
        list(executor.map(calculate_primes_chunk, ranges))
    return time.time() - start_time

# ==========================================
# INTERFAZ DE USUARIO (UI)
# ==========================================
def main():
    st.title("⚙️ Evaluación de Rendimiento: Secuencial vs. Paralelo")
    st.markdown("Análisis de métricas para Sistemas Distribuidos: **Tiempo de Ejecución, Aceleración, Eficiencia y Escalabilidad.**")

    # Controles de simulación en la barra lateral
    st.sidebar.header("Parámetros de Simulación")
    limit = st.sidebar.number_input("Tamaño de la carga (N)", min_value=100000, max_value=10000000, value=2000000, step=100000)
    max_workers = st.sidebar.slider("Número máximo de Trabajadores (Workers)", min_value=2, max_value=multiprocessing.cpu_count(), value=4)
    
    if st.sidebar.button("🚀 Ejecutar Análisis", use_container_width=True):
        results = []
        
        with st.spinner("Calculando tiempo secuencial (1 Worker)..."):
            t_seq = run_sequential(limit)
            results.append({"Workers": 1, "Tiempo (s)": t_seq, "Aceleración (S)": 1.0, "Eficiencia (E)": 1.0})

        progress_bar = st.progress(0)
        
        # Evaluar para cada cantidad de trabajadores
        for w in range(2, max_workers + 1):
            with st.spinner(f"Evaluando con {w} trabajadores..."):
                t_par = run_parallel(limit, w)
                speedup = t_seq / t_par if t_par > 0 else 0
                efficiency = speedup / w
                
                results.append({
                    "Workers": w,
                    "Tiempo (s)": t_par,
                    "Aceleración (S)": speedup,
                    "Eficiencia (E)": efficiency
                })
            progress_bar.progress((w - 1) / (max_workers - 1))
            
        st.success("¡Análisis completado!")

        # Mostrar métricas en tarjetas
        df_results = pd.DataFrame(results)
        
        st.subheader("📊 Métricas de Rendimiento")
        col1, col2, col3, col4 = st.columns(4)
        best_time = df_results['Tiempo (s)'].min()
        max_speedup = df_results['Aceleración (S)'].max()
        col1.metric("Tiempo Secuencial", f"{t_seq:.2f} s")
        col2.metric("Mejor Tiempo Paralelo", f"{best_time:.2f} s")
        col3.metric("Aceleración Máxima", f"{max_speedup:.2x}")
        col4.metric("Carga Evaluada (N)", f"{limit:,}")

        # Mostrar tabla de datos
        st.dataframe(df_results.style.format({
            "Tiempo (s)": "{:.4f}",
            "Aceleración (S)": "{:.4f}",
            "Eficiencia (E)": "{:.4f}"
        }), use_container_width=True)

        # Gráficas interactivas
        st.subheader("📈 Gráficas de Análisis")
        c1, c2 = st.columns(2)
        
        with c1:
            fig_time = px.line(df_results, x="Workers", y="Tiempo (s)", markers=True, title="Tiempo de Ejecución vs. Trabajadores")
            st.plotly_chart(fig_time, use_container_width=True)
            
            fig_eff = px.line(df_results, x="Workers", y="Eficiencia (E)", markers=True, title="Eficiencia (E) vs. Trabajadores")
            fig_eff.add_hline(y=1.0, line_dash="dash", line_color="red", annotation_text="Eficiencia Ideal (1.0)")
            st.plotly_chart(fig_eff, use_container_width=True)

        with c2:
            fig_speedup = px.line(df_results, x="Workers", y="Aceleración (S)", markers=True, title="Aceleración (Speedup) vs. Trabajadores")
            # Línea de aceleración ideal (S = Workers)
            fig_speedup.add_trace(go.Scatter(x=df_results["Workers"], y=df_results["Workers"], mode='lines', name='Aceleración Ideal', line=dict(dash='dash', color='red')))
            st.plotly_chart(fig_speedup, use_container_width=True)

if __name__ == "__main__":
    main()