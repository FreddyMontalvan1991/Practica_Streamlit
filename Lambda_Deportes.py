"""
Sistema de Recomendación de Deportes - Arquitectura Lambda con Streamlit
Autor: Sistema Lambda Sports
Ejecutar con: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import plotly.express as px
import plotly.graph_objects as go

# ============= CLASES DEL SISTEMA LAMBDA =============

class CapaBatch:
    """Análisis histórico de preferencias deportivas"""
    
    def __init__(self):
        self.historial = {}
        self.deportes = ["Fútbol", "Baloncesto", "Tenis", "Natación", "Ciclismo",
                        "Running", "Volleyball", "Yoga", "CrossFit", "Boxeo"]
        
    def cargar_historial(self, usuario_id: str, actividades: List[Dict]):
        if usuario_id not in self.historial:
            self.historial[usuario_id] = []
        self.historial[usuario_id].extend(actividades)
        
    def analizar_preferencias(self, usuario_id: str) -> Dict[str, float]:
        if usuario_id not in self.historial:
            return {d: 0.5 for d in self.deportes}
        
        pref = {d: 0.0 for d in self.deportes}
        for act in self.historial[usuario_id]:
            deporte = act.get("deporte")
            calif = act.get("calificacion", 3) / 5.0
            duracion = act.get("duracion_min", 0)
            frecuencia = act.get("frecuencia_semanal", 1)
            
            if deporte in pref:
                pref[deporte] += calif * (1 + duracion/100) * frecuencia
        
        max_score = max(pref.values()) if max(pref.values()) > 0 else 1
        return {k: v/max_score for k, v in pref.items()}
    
    def obtener_estadisticas(self, usuario_id: str) -> Dict:
        if usuario_id not in self.historial:
            return {}
        
        actividades = self.historial[usuario_id]
        deportes_count = {}
        total_duracion = 0
        total_calorias = 0
        
        for act in actividades:
            dep = act.get("deporte")
            deportes_count[dep] = deportes_count.get(dep, 0) + 1
            total_duracion += act.get("duracion_min", 0)
            total_calorias += act.get("calorias_quemadas", 0)
        
        return {
            "total_actividades": len(actividades),
            "deportes_practicados": len(deportes_count),
            "total_minutos": total_duracion,
            "total_calorias": total_calorias,
            "deporte_favorito": max(deportes_count.items(), key=lambda x: x[1])[0] if deportes_count else "N/A",
            "distribucion": deportes_count
        }


class CapaVelocidad:
    """Incorpora datos en tiempo real"""
    
    def __init__(self):
        self.eventos = []
        self.contexto = {}
        
    def actualizar_contexto(self, clima: str, hora: int, energia: int, 
                           temperatura: int, distancia_gym: float, presupuesto: int):
        self.contexto = {
            "clima": clima,
            "hora": hora,
            "energia": energia,
            "temperatura": temperatura,
            "distancia_gym": distancia_gym,
            "presupuesto": presupuesto
        }
    
    def ajustar_por_contexto(self, pref: Dict[str, float]) -> Dict[str, float]:
        ajustes = pref.copy()
        clima = self.contexto.get("clima", "despejado")
        hora = self.contexto.get("hora", 12)
        energia = self.contexto.get("energia", 5)
        temp = self.contexto.get("temperatura", 20)
        distancia = self.contexto.get("distancia_gym", 5)
        presupuesto = self.contexto.get("presupuesto", 50)
        
        # Ajustes por clima
        if clima in ["Lluvia", "Tormenta"]:
            ajustes["Natación"] *= 1.3
            ajustes["Yoga"] *= 1.3
            ajustes["Fútbol"] *= 0.6
            ajustes["Ciclismo"] *= 0.5
        else:
            ajustes["Ciclismo"] *= 1.3
            ajustes["Running"] *= 1.2
        
        # Ajustes por temperatura
        if temp < 10:
            ajustes["Natación"] *= 0.7
            ajustes["Yoga"] *= 1.4
            ajustes["CrossFit"] *= 1.2
        elif temp > 30:
            ajustes["Natación"] *= 1.5
            ajustes["Running"] *= 0.7
            ajustes["Yoga"] *= 1.2
        
        # Ajustes por distancia al gym
        if distancia > 5:
            ajustes["Running"] *= 1.4
            ajustes["Ciclismo"] *= 1.3
            ajustes["CrossFit"] *= 0.6
            ajustes["Boxeo"] *= 0.6
        else:
            ajustes["CrossFit"] *= 1.3
            ajustes["Boxeo"] *= 1.3
            ajustes["Volleyball"] *= 1.2
        
        # Ajustes por presupuesto
        if presupuesto < 30:
            ajustes["Running"] *= 1.5
            ajustes["Yoga"] *= 1.3
            ajustes["Tenis"] *= 0.6
            ajustes["Natación"] *= 0.7
        elif presupuesto > 100:
            ajustes["Tenis"] *= 1.4
            ajustes["Natación"] *= 1.3
            ajustes["CrossFit"] *= 1.3
        
        # Ajustes por hora
        if hora < 10:
            ajustes["Running"] *= 1.3
            ajustes["Yoga"] *= 1.2
        elif hora > 20:
            ajustes["Yoga"] *= 1.4
        
        # Ajustes por energía
        if energia <= 4:
            ajustes["Yoga"] *= 1.5
            ajustes["CrossFit"] *= 0.5
        elif energia >= 7:
            ajustes["CrossFit"] *= 1.4
            ajustes["Running"] *= 1.3
        
        return ajustes


class CapaServicio:
    """Combina Batch y Velocidad para recomendaciones finales"""
    
    def __init__(self, batch: CapaBatch, velocidad: CapaVelocidad):
        self.batch = batch
        self.vel = velocidad
        
    def recomendar(self, usuario_id: str, top_n: int = 5) -> List[Tuple[str, float, str]]:
        pref_batch = self.batch.analizar_preferencias(usuario_id)
        pref_ajustadas = self.vel.ajustar_por_contexto(pref_batch)
        
        ordenados = sorted(pref_ajustadas.items(), key=lambda x: x[1], reverse=True)
        
        recomendaciones = []
        for deporte, score in ordenados[:top_n]:
            razon = self._generar_razon(deporte)
            recomendaciones.append((deporte, round(score, 2), razon))
        
        return recomendaciones
    
    def _generar_razon(self, deporte: str) -> str:
        razones = []
        ctx = self.vel.contexto
        
        if ctx.get("temperatura", 20) > 30 and deporte == "Natación":
            razones.append("refresca con el calor")
        elif ctx.get("temperatura", 20) < 10 and deporte in ["Yoga", "CrossFit"]:
            razones.append("perfecto para clima frío")
        
        if ctx.get("distancia_gym", 5) > 5 and deporte in ["Running", "Ciclismo"]:
            razones.append("no requiere gimnasio")
        
        if ctx.get("presupuesto", 50) < 30 and deporte in ["Running", "Yoga"]:
            razones.append("económico")
        elif ctx.get("presupuesto", 50) > 100 and deporte == "Tenis":
            razones.append("sport premium")
        
        if ctx.get("energia", 5) >= 7 and deporte in ["CrossFit", "Running"]:
            razones.append("aprovecha tu energía")
        elif ctx.get("energia", 5) <= 4 and deporte == "Yoga":
            razones.append("relájate")
        
        return ", ".join(razones[:2]) if razones else "basado en tus preferencias"


class SistemaRecomendacionDeportes:
    """Sistema completo Lambda"""
    
    def __init__(self):
        self.batch = CapaBatch()
        self.vel = CapaVelocidad()
        self.servicio = CapaServicio(self.batch, self.vel)
        
    def cargar_datos(self, usuario_id: str, actividades: List[Dict]):
        self.batch.cargar_historial(usuario_id, actividades)
        
    def actualizar_contexto(self, clima: str, hora: int, energia: int,
                           temperatura: int, distancia_gym: float, presupuesto: int):
        self.vel.actualizar_contexto(clima, hora, energia, temperatura, distancia_gym, presupuesto)
        
    def recomendar(self, usuario_id: str, top_n: int = 5):
        return self.servicio.recomendar(usuario_id, top_n)
    
    def obtener_estadisticas(self, usuario_id: str):
        return self.batch.obtener_estadisticas(usuario_id)


# ============= GENERADOR DE DATOS =============

def generar_dataset_500_registros():
    """Genera 500 registros de actividades deportivas"""
    deportes = ["Fútbol", "Baloncesto", "Tenis", "Natación", "Ciclismo",
                "Running", "Volleyball", "Yoga", "CrossFit", "Boxeo"]
    
    usuarios = [f"usuario_{str(i).zfill(3)}" for i in range(1, 51)]
    dataset = []
    
    fecha_inicio = datetime(2025, 1, 1)
    
    for i in range(500):
        registro = {
            "id": i + 1,
            "usuario_id": random.choice(usuarios),
            "deporte": random.choice(deportes),
            "calificacion": random.randint(1, 5),
            "duracion_min": random.choice([20, 30, 45, 60, 90, 120]),
            "frecuencia_semanal": random.randint(1, 7),
            "fecha": (fecha_inicio + timedelta(days=random.randint(0, 300))).strftime("%Y-%m-%d"),
            "hora_inicio": random.randint(6, 22),
            "calorias_quemadas": random.randint(150, 800),
            "ubicacion": random.choice(["Gimnasio", "Parque", "Casa", "Club deportivo", "Playa"])
        }
        dataset.append(registro)
    
    return dataset


# ============= INICIALIZACIÓN DEL SISTEMA =============

@st.cache_resource
def inicializar_sistema():
    """Inicializa el sistema y carga datos"""
    sistema = SistemaRecomendacionDeportes()
    dataset = generar_dataset_500_registros()
    
    for registro in dataset:
        usuario = registro["usuario_id"]
        sistema.cargar_datos(usuario, [registro])
    
    return sistema, dataset


# ============= INTERFAZ STREAMLIT =============

def main():
    st.set_page_config(
        page_title="Sistema de Recomendación de Deportes",
        page_icon="🏃‍♂️",
        layout="wide"
    )
    
    # Header
    st.title("🏃‍♂️ Sistema de Recomendación de Deportes")
    st.markdown("### Arquitectura Lambda en Acción")
    st.markdown("---")
    
    # Inicializar sistema
    sistema, dataset = inicializar_sistema()
    
    # Sidebar - Configuración
    st.sidebar.header("⚙️ Configuración")
    
    # Selección de usuario
    usuarios_disponibles = sorted(list(set([d["usuario_id"] for d in dataset])))
    usuario_seleccionado = st.sidebar.selectbox(
        "👤 Selecciona Usuario",
        usuarios_disponibles,
        index=0
    )
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("🌡️ Contexto en Tiempo Real")
    
    # Contexto en tiempo real
    col1, col2 = st.sidebar.columns(2)
    
    with col1:
        clima = st.selectbox(
            "☁️ Clima",
            ["Despejado", "Nublado", "Lluvia", "Tormenta"]
        )
        
        hora = st.slider(
            "🕐 Hora del día",
            min_value=0,
            max_value=23,
            value=14
        )
        
        energia = st.slider(
            "⚡ Nivel de energía",
            min_value=1,
            max_value=10,
            value=7
        )
    
    with col2:
        temperatura = st.slider(
            "🌡️ Temperatura (°C)",
            min_value=-5,
            max_value=45,
            value=20
        )
        
        distancia_gym = st.slider(
            "🏢 Distancia gym (km)",
            min_value=0.5,
            max_value=15.0,
            value=3.0,
            step=0.5
        )
        
        presupuesto = st.slider(
            "💰 Presupuesto ($/mes)",
            min_value=10,
            max_value=200,
            value=50,
            step=10
        )
    
    # Actualizar contexto
    sistema.actualizar_contexto(clima, hora, energia, temperatura, distancia_gym, presupuesto)
    
    # Botón de recomendación
    if st.sidebar.button("🎯 Generar Recomendaciones", type="primary", use_container_width=True):
        st.session_state.generar = True
    
    # Layout principal
    tab1, tab2, tab3, tab4 = st.tabs(["🎯 Recomendaciones", "📊 Estadísticas Usuario", "📈 Dataset", "ℹ️ Info Sistema"])
    
    # TAB 1: RECOMENDACIONES
    with tab1:
        st.header(f"Recomendaciones para {usuario_seleccionado}")
        
        # Mostrar contexto actual
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        with col1:
            st.metric("☁️ Clima", clima)
        with col2:
            st.metric("🕐 Hora", f"{hora}:00")
        with col3:
            st.metric("⚡ Energía", f"{energia}/10")
        with col4:
            st.metric("🌡️ Temp.", f"{temperatura}°C")
        with col5:
            st.metric("🏢 Distancia", f"{distancia_gym} km")
        with col6:
            st.metric("💰 Presup.", f"${presupuesto}")
        
        st.markdown("---")
        
        # Generar recomendaciones
        recomendaciones = sistema.recomendar(usuario_seleccionado, top_n=10)
        
        # Top 5 Recomendaciones destacadas
        st.subheader("🏆 Top 5 Recomendaciones")
        
        cols = st.columns(5)
        for i, (deporte, score, razon) in enumerate(recomendaciones[:5]):
            with cols[i]:
                st.markdown(f"""
                <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            padding: 20px; border-radius: 10px; text-align: center; color: white;'>
                    <h2 style='margin:0; color: white;'>#{i+1}</h2>
                    <h3 style='margin:10px 0; color: white;'>{deporte}</h3>
                    <p style='font-size: 24px; margin: 10px 0; color: white;'><b>{score}</b></p>
                    <p style='font-size: 12px; margin: 0; color: #f0f0f0;'>{razon}</p>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Todas las recomendaciones en tabla
        st.subheader("📋 Ranking Completo")
        df_recs = pd.DataFrame(recomendaciones, columns=["Deporte", "Score", "Razón"])
        df_recs.insert(0, "Ranking", range(1, len(df_recs) + 1))
        
        st.dataframe(
            df_recs,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Ranking": st.column_config.NumberColumn("🏅", width="small"),
                "Deporte": st.column_config.TextColumn("🏃‍♂️ Deporte", width="medium"),
                "Score": st.column_config.ProgressColumn("📊 Score", min_value=0, max_value=1, format="%.2f"),
                "Razón": st.column_config.TextColumn("💡 Razón", width="large")
            }
        )
        
        # Gráfico de barras
        st.subheader("📊 Visualización de Scores")
        fig = px.bar(
            df_recs,
            x="Deporte",
            y="Score",
            color="Score",
            color_continuous_scale="Viridis",
            title="Scores de Recomendación por Deporte"
        )
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    # TAB 2: ESTADÍSTICAS USUARIO
    with tab2:
        st.header(f"📊 Perfil de {usuario_seleccionado}")
        
        stats = sistema.obtener_estadisticas(usuario_seleccionado)
        
        if stats:
            # Métricas principales
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("📅 Actividades Totales", stats["total_actividades"])
            with col2:
                st.metric("🏃‍♂️ Deportes Practicados", stats["deportes_practicados"])
            with col3:
                st.metric("⏱️ Total Minutos", f"{stats['total_minutos']:,}")
            with col4:
                st.metric("🔥 Total Calorías", f"{stats['total_calorias']:,}")
            
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("⭐ Deporte Favorito")
                st.markdown(f"### {stats['deporte_favorito']}")
                
                # Gráfico de distribución
                if stats["distribucion"]:
                    df_dist = pd.DataFrame(
                        list(stats["distribucion"].items()),
                        columns=["Deporte", "Frecuencia"]
                    ).sort_values("Frecuencia", ascending=False)
                    
                    fig = px.pie(
                        df_dist,
                        values="Frecuencia",
                        names="Deporte",
                        title="Distribución de Deportes Practicados"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.subheader("📈 Historial de Actividades")
                
                # Obtener actividades del usuario
                actividades_usuario = [d for d in dataset if d["usuario_id"] == usuario_seleccionado]
                df_actividades = pd.DataFrame(actividades_usuario)
                df_actividades["fecha"] = pd.to_datetime(df_actividades["fecha"])
                
                # Línea de tiempo
                actividades_por_mes = df_actividades.groupby(
                    df_actividades["fecha"].dt.to_period("M")
                ).size().reset_index()
                actividades_por_mes.columns = ["Mes", "Cantidad"]
                actividades_por_mes["Mes"] = actividades_por_mes["Mes"].astype(str)
                
                fig = px.line(
                    actividades_por_mes,
                    x="Mes",
                    y="Cantidad",
                    title="Actividades por Mes",
                    markers=True
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No hay datos disponibles para este usuario")
    
    # TAB 3: DATASET
    with tab3:
        st.header("📈 Análisis del Dataset Completo")
        
        df = pd.DataFrame(dataset)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("📝 Total Registros", len(df))
        with col2:
            st.metric("👥 Usuarios Únicos", df["usuario_id"].nunique())
        with col3:
            st.metric("🏃‍♂️ Deportes", df["deporte"].nunique())
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Deportes más populares
            deportes_pop = df["deporte"].value_counts().reset_index()
            deportes_pop.columns = ["Deporte", "Frecuencia"]
            
            fig = px.bar(
                deportes_pop,
                x="Deporte",
                y="Frecuencia",
                title="Deportes Más Populares",
                color="Frecuencia",
                color_continuous_scale="Blues"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Distribución de calificaciones
            fig = px.histogram(
                df,
                x="calificacion",
                title="Distribución de Calificaciones",
                nbins=5,
                color_discrete_sequence=["#667eea"]
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Tabla de datos
        st.subheader("📋 Dataset Completo")
        st.dataframe(df, use_container_width=True, height=400)
        
        # Descargar dataset
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Descargar Dataset CSV",
            data=csv,
            file_name="dataset_deportes_500.csv",
            mime="text/csv",
        )
    
    # TAB 4: INFO SISTEMA
    with tab4:
        st.header("ℹ️ Arquitectura Lambda del Sistema")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            ### 🗄️ Capa Batch
            **Función:** Análisis histórico
            
            - Procesa datos históricos completos
            - Calcula preferencias base del usuario
            - Identifica patrones y tendencias
            - Considera: calificaciones, duración, frecuencia
            """)
        
        with col2:
            st.markdown("""
            ### ⚡ Capa de Velocidad
            **Función:** Datos en tiempo real
            
            - Ajusta recomendaciones al contexto actual
            - Variables en tiempo real:
              - Clima y temperatura
              - Hora del día
              - Nivel de energía
              - Distancia al gimnasio
              - Presupuesto disponible
            """)
        
        with col3:
            st.markdown("""
            ### 🎯 Capa de Servicio
            **Función:** Combinación final
            
            - Integra Batch + Velocidad
            - Genera recomendaciones personalizadas
            - Proporciona razones explicativas
            - Ranking dinámico de deportes
            """)
        
        st.markdown("---")
        
        st.subheader("🔧 Variables del Sistema")
        
        variables_info = {
            "Variable": ["Clima", "Hora", "Energía", "Temperatura", "Distancia Gym", "Presupuesto"],
            "Tipo": ["Tiempo Real", "Tiempo Real", "Tiempo Real", "Tiempo Real", "Tiempo Real", "Tiempo Real"],
            "Impacto": [
                "Favorece deportes indoor/outdoor según condiciones",
                "Ajusta según momento del día (mañana/tarde/noche)",
                "Recomienda intensidad según nivel energético",
                "Considera confort térmico para cada deporte",
                "Prioriza deportes según accesibilidad",
                "Filtra opciones según recursos económicos"
            ]
        }
        
        df_vars = pd.DataFrame(variables_info)
        st.dataframe(df_vars, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        
        st.info("""
        **💡 Cómo usar el sistema:**
        1. Selecciona un usuario en el sidebar
        2. Ajusta las variables de contexto (clima, hora, energía, temperatura, distancia, presupuesto)
        3. Haz clic en "Generar Recomendaciones"
        4. Explora las diferentes pestañas para ver recomendaciones, estadísticas y análisis del dataset
        """)


if __name__ == "__main__":
    main()