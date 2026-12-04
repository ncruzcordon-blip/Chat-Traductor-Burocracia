import os

from langchain_openai import ChatOpenAI
import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from typing import Literal
from pydantic import BaseModel, Field

# CAMBIO: se importa la clase de dentro de cada archivo
from PestanaFicha import PestanaFicha
from PestanaExplicacion import PestanaExplicacion
from PestanaChat import PestanaChat
from PestanaBorrador import PestanaBorrador


class FichaNotificacion(BaseModel):
    organismo: str = Field(description="Quién envía la notificación")
    tipo_tramite: str = Field(description="Multa, requerimiento, liquidación, resolución...")
    resumen: str = Field(description="Qué ha pasado, en una frase clara")
    referencia: str | None = Field(default=None, description="Número de expediente o referencia, o None")
    fecha_notificacion: str | None = Field(default=None, description="Fecha en formato AAAA-MM-DD, o None")
    importe: float | None = Field(default=None, description="Importe a pagar en euros. None si no hay que pagar")
    importe_reducido: float | None = Field(default=None, description="Importe con descuento por pronto pago, o None")
    plazo_dias: int | None = Field(default=None, description="Días del plazo principal, o None")
    plazo_texto: str = Field(description="Descripción del plazo (ej: '20 días naturales', '10 días hábiles', 'Hasta 21/12/2026')")
    accion_requerida: str = Field(description="Qué tiene que hacer el destinatario")
    consecuencias: str = Field(description="Qué pasa si no hace nada")
    # CAMBIO: si el documento no tiene opciones, queda una lista vacía
    opciones: list[str] = Field(default_factory=list, description="Lista de opciones que ofrece el documento")
    urgencia: Literal["alta", "media", "baja"] = Field(description="Solo puede ser 'alta', 'media' o 'baja'")


st.title("Traductor de Burocracia")
st.markdown("Este es un chatbot enfocado para traducir un documento burocrático para facilitar su entendimiento")

# CAMBIO: aviso de uso responsable (lo pide la práctica)
st.info("⚠️ Herramienta orientativa: no sustituye el asesoramiento de un profesional.")

with st.sidebar:
    st.header("⚙️ Configuración")
    proveedor = st.radio(
        label="Proveedor",
        options=["OpenAI", "Google Gemini", "DeepSeek"],
        index=2
    )

    # CAMBIO: "OpenAI" escrito igual que en la lista de arriba
    if proveedor == "OpenAI":
        modelos_disponibles = ["gpt-4o-mini", "gpt-4o"]
    elif proveedor == "Google Gemini":
        modelos_disponibles = ["gemini-2.5-flash", "gemini-2.5-pro"]
    else:  # DeepSeek
        # CAMBIO: modelos actuales de DeepSeek
        modelos_disponibles = ["deepseek-v4-flash", "deepseek-v4-pro"]

    modelo_seleccionado = st.selectbox(
        label="Modelo",
        options=modelos_disponibles,
        index=0
    )

    st.write("")

    temperatura = st.slider(
        label="Temperatura (explicación y borrador)",
        min_value=0.0,
        max_value=1.0,
        value=0.4,
        step=0.1
    )

    nivel_explicacion = st.selectbox(
        label="Nivel de explicación",
        options=["Bajo", "Medio", "Alto"],
        index=1
    )

    if st.button("🔄 Analizar otra notificación", use_container_width=True):
        st.session_state.clear()
        st.rerun()


def obtener_llm(proveedor: str, modelo: str, temp: float):
    if proveedor == "OpenAI":
        return ChatOpenAI(model=modelo, temperature=temp)

    elif proveedor == "Google Gemini":
        return ChatGoogleGenerativeAI(model=modelo, temperature=temp)

    elif proveedor == "DeepSeek":
        # DeepSeek usa el protocolo de OpenAI cambiando la URL base y la API Key
        return ChatOpenAI(
            model=modelo,
            temperature=temp,
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com"
        )


# MANTENER SESIÓN
for clave, valor_inicial in {
    "documento": "",
    "ficha": None,
    "explicacion": "",
    "nivel_usado": None,
    "historial": [],
    "borrador": "",
}.items():
    if clave not in st.session_state:
        st.session_state[clave] = valor_inicial


# PANTALLA SUBIDA DE ARCHIVO
if st.session_state.ficha is None:
    # CAMBIO: solo .txt y .md (un PDF no se puede leer así)
    archivo = st.file_uploader("Sube la notificación (.txt o .md)", type=["txt", "md"])
    texto_pegado = st.text_area("O pega aquí el texto de la notificación:", height=200)

    if st.button("🔍 Analizar notificación", type="primary"):
        if archivo is not None:
            texto = archivo.getvalue().decode("utf-8").strip()
        else:
            texto = texto_pegado.strip()

        if not texto:
            st.warning("Sube un archivo o pega el texto antes de analizar.")
            st.stop()

        try:
            with st.spinner("Extrayendo datos de la notificación..."):
                llm_cero = obtener_llm(proveedor, modelo_seleccionado, temp=0.0)
                prompt_ficha = ChatPromptTemplate.from_messages([
                    ("system", "Extrae los datos de esta notificación. No inventes datos; si algo no aparece, déjalo en None."),
                    ("human", "{doc}")
                ])
                # CAMBIO: method="function_calling" para que DeepSeek devuelva bien la ficha
                cadena_ficha = prompt_ficha | llm_cero.with_structured_output(
                    FichaNotificacion, method="function_calling"
                )

                st.session_state.ficha = cadena_ficha.invoke({"doc": texto})
                st.session_state.documento = texto
        except Exception as e:
            st.error("Error al analizar el documento con la IA.")
            st.info(f"Detalle: {e}")
            st.stop()

        # CAMBIO: st.rerun() fuera del try
        st.rerun()

    st.stop()


# PESTAÑAS

with st.expander("📄 Ver documento original"):
    st.text(st.session_state.documento)

llm_actual = obtener_llm(proveedor, modelo_seleccionado, temperatura)

tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Ficha",
    "💬 Explicación",
    "❓ Preguntas",
    "✍️ Borrador de respuesta"
])

with tab1:
    PestanaFicha().mostrar(st.session_state.ficha)

with tab2:
    PestanaExplicacion().mostrar(
        st.session_state.documento,
        st.session_state.ficha,
        llm_actual,
        nivel_explicacion
    )

with tab3:
    PestanaChat().mostrar(
        st.session_state.documento,
        st.session_state.ficha,
        llm_actual
    )

with tab4:
    PestanaBorrador().mostrar(
        st.session_state.documento,
        st.session_state.ficha,
        llm_actual
    )