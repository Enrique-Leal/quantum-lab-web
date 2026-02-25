import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import quantum_engine_rust
import time
from scipy.special import hermite
from math import factorial

# Configuración de página
st.set_page_config(page_title="Laboratorio HW Cuántico", layout="wide")
st.title("⚛️ Laboratorio Virtual de Hardware Cuántico")
st.markdown("Experimenta en **tiempo real** con el control de microondas de un Transmón Superconductor. El cálculo diferencial es ejecutado por el núcleo numérico de **Rust** en el backend en milisegundos.")

# Funciones cacheadas
@st.cache_data
def ho_eigenstate(n, phi, m_omega=1.0):
    ksi = np.sqrt(m_omega) * phi
    prefactor = 1.0 / np.sqrt((2**n) * factorial(n)) * (m_omega / np.pi)**0.25
    H_n = hermite(n)(ksi)
    psi = prefactor * np.exp(-0.5 * ksi**2) * H_n
    return psi.astype(np.complex128)

# === BARRA LATERAL (CONTROLES) ===
st.sidebar.header("🎛️ Panel de Control Láser (RF)")

target_gate = st.sidebar.selectbox(
    "Compuerta Lógica a Ejecutar",
    ("Compuerta NOT (Flip de Pi)", "Compuerta Hadamard (Flip de Pi/2)")
)

duration = st.sidebar.slider("⏱️ Duración del Pulso (Nanosegundos)", min_value=1.0, max_value=50.0, value=20.0, step=1.0)

st.sidebar.markdown("---")
st.sidebar.header("🏭 Especificaciones de Manufactura del Chip")
Ej_target = st.sidebar.slider("E_J (Energía de Josephson / Alto de Barrera) [GHz]", 5.0, 30.0, 15.0, 0.5)
Ec_target = st.sidebar.slider("E_C (Energía Capacitiva / Ancho de Antena) [GHz]", 0.1, 1.0, 0.3, 0.05)
# La anarmonicidad en GHz para Transmones es aproximadamente -Ec
anharmonicity_mhz = -Ec_target * 1000.0

st.sidebar.markdown("---")
st.sidebar.header("🛠️ Mitigación de Errores")
usa_drag = st.sidebar.checkbox("✅ Activar Corrección DRAG", value=True)
drag_coef = st.sidebar.slider("Coeficiente DRAG", 0.0, 1.0, 0.5, 0.05) if usa_drag else 0.0
gamma = st.sidebar.slider("Ruido Térmico (Lindblad Γ)", 0.0, 0.05, 0.005, 0.001)

st.sidebar.markdown("---")
st.sidebar.info("Utilizando el inmenso poder paralelo de Rust. El backend calcula Strang Splitting 1D interactivo en ~0.2s.")

# === TABS ===
tab1, tab2, tab3 = st.tabs([
    "1. Fuga y Poblaciones (Integrador RK4)", 
    "2. Valle de Josephson Físico (Strang Splitting 1D)", 
    "3. Geometría 2D Termodinámica (Strang Splitting 2D)"
])

# === BACKEND MATEMÁTICO UNIVERSAL ===
dt = 0.01 
steps = int(duration / dt)
time_arr = np.linspace(0, duration, steps)

# Física en GHz angulares
anharm_rad = 2.0 * np.pi * (abs(anharmonicity_mhz) / 1000.0)

# Diseño de la envolvente
sigma = duration / 4.0
mu = duration / 2.0
area = np.pi if "NOT" in target_gate else np.pi / 2.0
A = area / (sigma * np.sqrt(2 * np.pi))

I_pulse = A * np.exp(-0.5 * ((time_arr - mu) / sigma)**2)

if usa_drag:
    dI_dt = -((time_arr - mu) / sigma**2) * I_pulse
    Q_pulse = -dI_dt / anharm_rad * drag_coef
else:
    Q_pulse = np.zeros_like(I_pulse)

with tab1:
    # LLAMADA AL MOTOR DE RUST (RK4)
    t0 = time.time()
    # Enviamos anarmonicidad negativa
    populations = quantum_engine_rust.evolve_drag_pulse_rust(I_pulse, Q_pulse, dt, -anharm_rad)
    t1 = time.time()
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("1. Ondas de Radiofrecuencia (El Láser)")
        fig_rf, ax_rf = plt.subplots(figsize=(6, 4))
        ax_rf.plot(time_arr, I_pulse, label='Pulso In-Phase $I(t)$', color='#1f77b4', lw=2)
        ax_rf.plot(time_arr, Q_pulse, label='Pulso Cuadratura $Q(t)$', color='#d62728', lw=2, linestyle='--')
        ax_rf.set_ylabel("Amplitud de Conducción (GHz)", color='white')
        ax_rf.set_xlabel("Tiempo (ns)", color='white')
        ax_rf.grid(True, alpha=0.2)
        ax_rf.legend()
        fig_rf.patch.set_facecolor('#0e1117'); ax_rf.set_facecolor('#0e1117'); ax_rf.tick_params(colors='white'); [s.set_edgecolor('white') for s in ax_rf.spines.values()]
        st.pyplot(fig_rf)
        
    with col2:
        st.subheader("2. Física del Electrón Físico (Poblaciones)")
        fig_pop, ax_pop = plt.subplots(figsize=(6, 4))
        ax_pop.plot(time_arr, populations[:, 0], label='Estado Fundamental $|0\\rangle$', color='#7f7f7f', lw=2)
        ax_pop.plot(time_arr, populations[:, 1], label='Estado Lógico $|1\\rangle$', color='#2ca02c', lw=2)
        ax_pop.plot(time_arr, populations[:, 2]*100, label='Fuga Ilegal al $|2\\rangle$ (x100)', color='#ff7f0e', lw=2)
        ax_pop.set_ylabel("Probabilidad", color='white')
        ax_pop.set_xlabel("Tiempo (ns)", color='white')
        ax_pop.grid(True, alpha=0.2)
        ax_pop.legend()
        fig_pop.patch.set_facecolor('#0e1117'); ax_pop.set_facecolor('#0e1117'); ax_pop.tick_params(colors='white'); [s.set_edgecolor('white') for s in ax_pop.spines.values()]
        st.pyplot(fig_pop)

    # NUEVA FILA PARA INDICADORES Y BLOCH
    st.markdown("---")
    st.subheader("3. Benchmarking Lógico y Esfera de Bloch")
    
    col_metric, col_bloch = st.columns([1, 2])
    
    with col_metric:
        # Fidelidad Lógica: Solapamiento poblacional con el estado Target al final del pulso
        target_idx = 1 if "NOT" in target_gate else 0.5 # Aproximación para Hadamard
        final_pop_0 = populations[-1, 0]
        final_pop_1 = populations[-1, 1]
        final_leakage = populations[-1, 2]
        
        fidelidad = final_pop_1 if "NOT" in target_gate else (0.5 - abs(0.5 - final_pop_1))*2.0
        
        st.metric(label="Fidelidad de Compuerta", value=f"{fidelidad * 100:.2f} %", delta=f"{-final_leakage*100:.3f}% Leakage", delta_color="inverse")
        st.info("La Fidelidad (Gate Fidelity) mide qué tan cerca llegó el electrón lógico a la compuerta cuántica prometida al final del láser.")
        
    with col_bloch:
        # Generar matemática de Esfera de Bloch Aproximada (con matplotlib 3D)
        fig_bloch = plt.figure(figsize=(5, 5))
        ax_bloch = fig_bloch.add_subplot(111, projection='3d')
        fig_bloch.patch.set_facecolor('#0e1117')
        ax_bloch.set_facecolor('#0e1117')
        
        # Dibujar Esfera
        u = np.linspace(0, 2 * np.pi, 20)
        v = np.linspace(0, np.pi, 20)
        x = np.outer(np.cos(u), np.sin(v))
        y = np.outer(np.sin(u), np.sin(v))
        z = np.outer(np.ones(np.size(u)), np.cos(v))
        ax_bloch.plot_wireframe(x, y, z, color="gray", alpha=0.15)
        
        # Trayectoria del Vector de Estado (Aproximación Z y XY por conservación de probabilidad)
        # Z es la inversión de población P0 - P1
        Z_traj = populations[:, 0] - populations[:, 1]
        # X e Y los asumimos de la fase de rotación del pulso (aproximación heurística rápida para visualización) 
        # Ya que RK4 solo devolvió poblaciones, no el spinor complejo completo
        phase_approx = np.cumsum(I_pulse) * dt * np.pi
        XY_mag = np.sqrt(np.clip(1.0 - Z_traj**2 - populations[:, 2], 0, 1))
        X_traj = XY_mag * np.cos(phase_approx)
        Y_traj = XY_mag * np.sin(phase_approx)
        
        ax_bloch.plot(X_traj, Y_traj, Z_traj, color="#00ff00", lw=2, label="Trayectoria Lógica")
        ax_bloch.scatter([X_traj[-1]], [Y_traj[-1]], [Z_traj[-1]], color="red", s=50, label="Estado Final")
        
        ax_bloch.set_xlim([-1, 1]); ax_bloch.set_ylim([-1, 1]); ax_bloch.set_zlim([-1, 1])
        ax_bloch.set_xticks([]); ax_bloch.set_yticks([]); ax_bloch.set_zticks([])
        ax_bloch.text(0, 0, 1.2, "|0⟩", color='white', ha='center')
        ax_bloch.text(0, 0, -1.2, "|1⟩", color='white', ha='center')
        ax_bloch.legend()
        st.pyplot(fig_bloch)
        
    st.caption(f"Cálculo RK4 resuelto por la librería de Rust en **{(t1-t0)*1000:.2f} milisegundos**.")
    
    st.markdown("---")
    st.markdown("### El Hamiltoniano en Tiempo Real (Matriz de Control y Rotaciones)")
    st.latex(r"\hat{H}(t) = \begin{pmatrix} 0 & 0 & 0 \\ 0 & \omega_q & 0 \\ 0 & 0 & 2\omega_q + \alpha \end{pmatrix} - \frac{1}{2} \begin{pmatrix} 0 & \Omega(t)^* & 0 \\ \Omega(t) & 0 & \sqrt{2}\Omega(t)^* \\ 0 & \sqrt{2}\Omega(t) & 0 \end{pmatrix}")
    
    drag_str = f"{-drag_coef:.3f} \cdot \dot{{I}}(t) / |\\alpha|" if usa_drag else "0"
    st.latex(rf"\Omega(t) = \underbrace{{I(t)}}_{{{A:.3f} \text{{ GHz}}}} + i \underbrace{{Q({drag_str})}}_{{\text{{DRAG Correction}}}}")
    st.latex(rf"\text{{Anarmonicidad }} (\alpha) = {anharmonicity_mhz} \text{{ MHz}} \quad | \quad \text{{Ruido de Lindblad }} (\Gamma) = {gamma}")

with tab2:
    st.subheader("3. Vista Subatómica: Electrón en el Valle de Josephson")
    st.markdown("Usa el deslizador de tiempo para ver cómo avanza el fotograma de la simulación espacial del electrón siendo sacudido por el pulso de láser DRAG.")
    
    # Strang Splitting backend call
    resolution = 512
    phi_max = np.pi * 3 
    phi = np.linspace(-phi_max, phi_max, resolution)
    d_phi = phi[1] - phi[0]
    
    Ej = Ej_target
    Ec = Ec_target
    w_p = np.sqrt(8.0 * Ej * Ec)
    m_omega = np.sqrt(Ej / (2.0 * Ec))
    
    psi0 = ho_eigenstate(0, phi, m_omega=m_omega)
    
    # Campo eléctrico oscilante con DRAG real: E_rf = I * cos(wt) + Q * sin(wt)
    pulse_spatial = I_pulse * np.cos((w_p - Ec) * time_arr) + Q_pulse * np.sin((w_p - Ec) * time_arr)
    
    # Amplifier para visibilidad gráfica
    pulse_spatial_visual = pulse_spatial * 1.5 
    
    t0_ss = time.time()
    # Call to spatial rust
    all_frames = quantum_engine_rust.evolve_transmon_spatial_rust(pulse_spatial_visual, phi, psi0, Ej, Ec, dt, gamma)
    t1_ss = time.time()
    
    num_frames = all_frames.shape[0]
    
    frame_slider = st.slider("Fotograma de Simulación Temporal (Ver Avance de Microondas)", 0, num_frames-1, 0, 1)
    
    fig_spatial, ax_sp = plt.subplots(figsize=(10, 5))
    V_fixed = -Ej * np.cos(phi)
    
    # Energías Propias (Eigenstates) aproximadas del Transmón
    E0 = -Ej + 0.5 * w_p - 0.25 * Ec
    E1 = E0 + (w_p - Ec)
    E2 = E1 + (w_p - 2 * Ec)
    
    ax_sp.plot(phi, V_fixed, color='gray', linestyle='--', label='$V(\\phi)$ (Pozo de Josephson)')
    
    # Dibujar los niveles o "escalones" del cráter
    ax_sp.axhline(E0, color='#7f7f7f', linestyle=':', label='Nivel $|0\\rangle$')
    ax_sp.axhline(E1, color='#2ca02c', linestyle=':', label='Nivel $|1\\rangle$ Target')
    ax_sp.axhline(E2, color='#ff7f0e', linestyle=':', label='Nivel $|2\\rangle$ Peligro (Fuga)')
    
    # Escalar la probabilidad para que visualmente viaje entre niveles
    vmax = np.max(all_frames[0])
    scale_factor = (E1 - E0) * 0.8 / vmax
    
    # El electrón comienza a "flotar" rígidamente montado sobre su nivel de energía local E0
    ax_sp.plot(phi, all_frames[frame_slider] * scale_factor + E0, color='cyan', linewidth=2, label='Nube de Electrones $|\\psi(\\phi, t)|^2$')
    
    t_approx = int((frame_slider / num_frames) * steps)
    if t_approx >= steps: t_approx = steps - 1
    
    v_dyn = V_fixed + pulse_spatial_visual[t_approx] * phi * 0.5
    ax_sp.plot(phi, v_dyn, color='red', alpha=0.3, label='Perturbación Láser Activa')
    
    ax_sp.set_ylim(-Ej * 1.5, Ej * 0.5)
    ax_sp.set_xlim(-np.pi * 1.5, np.pi * 1.5)
    ax_sp.set_xlabel('Fase Superconductora $\\phi$', color='white')
    ax_sp.set_ylabel('Energía', color='white')
    ax_sp.legend(loc='upper right', facecolor='black', labelcolor='white')
    
    fig_spatial.patch.set_facecolor('#0e1117'); ax_sp.set_facecolor('#0e1117'); ax_sp.tick_params(colors='white'); [s.set_edgecolor('white') for s in ax_sp.spines.values()]
    
    st.pyplot(fig_spatial)
    st.info(f"Cálculo Espacial Strang-Splitting Termodinámico (Lindblad) de {num_frames} frames resuelto por Rust en **{(t1_ss-t0_ss)*1000:.2f} milisegundos**.")
    
    st.markdown("---")
    st.markdown("### El Valle Cosénico y la Ecuación Diferencial Activa")
    st.latex(r"i\hbar \frac{\partial \psi(\phi, t)}{\partial t} = \left[ 4E_C \left( -i \frac{\partial}{\partial \phi} \right)^2 - E_J \cos(\phi) + \Omega(t)\phi \right] \psi(\phi, t)")
    # El valor interactivo de la perturbación láser en ESE tiempo exacto 
    st.latex(rf"E_J = {Ej} \text{{ GHz}} \quad | \quad E_C \approx {Ec:.3f} \text{{ GHz}} \quad | \quad \text{{Perturbación RF [t={time_arr[t_approx]:.2f}ns]}} = {pulse_spatial_visual[t_approx]:.4f} \text{{ GHz}}")

with tab3:
    st.subheader("4. Topología 2D Pura (Doble Rendija Cuántica)")
    st.markdown("Visualizando el entrelazamiento termodinámico libre original (Sin Transmón). Juega con el deslizador para atestiguar la Difracción Cuántica y Decoherencia calculada sobre una matriz de 256x256 por el motor **FFT de Rust**.")
    
    res_2d = 256
    dx = 20.0 / res_2d
    sig_2d = 1.0
    dt_2d = 0.005
    steps_2d = 60
    substeps = 5

    @st.cache_data
    def initialize_2d_state(res, dx_val, sig, ky_val):
        psi_init = np.zeros((res, res), dtype=np.complex128)
        for x in range(res):
            for y in range(res):
                px = (x - res/2) * dx_val
                py = (y - res/4) * dx_val 
                envelope = np.exp(-(px**2 + py**2) / (2 * sig**2)) * np.exp(1j * ky_val * py)
                psi_init[x, y] = envelope
        sq_norm = np.sum(np.abs(psi_init)**2)
        return psi_init / np.sqrt(sq_norm * dx_val**2)

    psi_initial = initialize_2d_state(res_2d, dx, sig_2d, 6.0)

    @st.cache_data
    def get_potential(res):
        pot_v = np.zeros((res, res), dtype=np.float64)
        b_y_start = int(res * 0.47)
        b_y_end = int(res * 0.53)
        slit1_x = int(res * 0.35)
        slit2_x = int(res * 0.65)
        slit_width = int(res * 0.03)
        pot_v[:, b_y_start:b_y_end] = 80.0
        pot_v[slit1_x-slit_width:slit1_x+slit_width, b_y_start:b_y_end] = 0.0
        pot_v[slit2_x-slit_width:slit2_x+slit_width, b_y_start:b_y_end] = 0.0
        return pot_v

    potential_v_2d = get_potential(res_2d)
    
    @st.cache_data(show_spinner=False)
    def compute_2d_engine(psi_in, pot_in, dx_in, dt_in, gamma_in, steps_in, subs_in):
        t_start = time.time()
        frames = quantum_engine_rust.evolve_time_reversal_rust(psi_in, pot_in, dx_in, dt_in, gamma_in, steps_in, subs_in)
        t_end = time.time()
        return frames, t_end - t_start
    
    all_frames_2d, exec_time = compute_2d_engine(psi_initial, potential_v_2d, dx, dt_2d, gamma, steps_2d, substeps)
    max_frames_2d = all_frames_2d.shape[0]
    
    frame_slider_2d = st.slider("Fotograma Tensor 3D", 0, max_frames_2d-1, 0, 1)
    
    fig_2d, ax_2d = plt.subplots(figsize=(6, 6))
    ax_2d.axis('off')
    
    vmax_val_2d = np.max(all_frames_2d[0]) * 0.4
    ax_2d.imshow(potential_v_2d.T, cmap='bone', alpha=0.4, origin='lower')
    ax_2d.imshow(all_frames_2d[frame_slider_2d].T, cmap='inferno', vmax=vmax_val_2d, origin='lower', alpha=0.85)
    
    fig_2d.patch.set_facecolor('#0e1117'); ax_2d.set_facecolor('#0e1117'); 
    st.pyplot(fig_2d)
    
    st.info(f"Cálculo Tensor 2D (Grid 256x256) delegado a Rust en {exec_time*1000:.2f} ms paralelos.")
    
    st.markdown("---")
    st.markdown("### Termodinámica 2D: Ecuación Maestra de Lindblad")
    st.latex(r"\frac{\partial \rho}{\partial t} = -\frac{i}{\hbar} [\hat{H}, \rho] + \sum_k \Gamma_k \left( L_k \rho L_k^\dagger - \frac{1}{2} \{L_k^\dagger L_k, \rho\} \right)")
    st.latex(rf"\text{{Tasa de Decoherencia Estocástica Simulada }} (\Gamma) = {gamma}")
    st.latex(rf"\text{{Dimensionalidad del Tensor Espacial: }} \mathbb{{C}}^{{{res_2d} \times {res_2d}}}")
