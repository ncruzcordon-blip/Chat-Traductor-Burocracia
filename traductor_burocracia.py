import os
import streamlit as st

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from typing import Literal
from pydantic import BaseModel, Field

from PestanaFicha import PestanaFicha
from PestanaExplicacion import PestanaExplicacion
from PestanaChat import PestanaChat
from PestanaBorrador import PestanaBorrador
from ErroresLLM import ClaveAusente, detalle_error, invocar


class CamposFicha(BaseModel):
    organismo: str = Field(description="Quién envía la notificación")
    tipo_tramite: str = Field(description="Multa, requerimiento, liquidación, resolución...")
    resumen: str = Field(description="Qué ha pasado, en una frase clara")
    referencia: str | None = Field(default=None, description="Número de expediente o referencia, o None")
    fecha_notificacion: str | None = Field(default=None, description="Fecha en formato AAAA-MM-DD, o None")
    importe: float | None = Field(default=None, description="Importe a pagar en euros. None si no hay que pagar")
    importe_reducido: float | None = Field(default=None, description="Importe con descuento por pronto pago, o None")
    plazo_dias: int | None = Field(default=None, description="Días del plazo principal, o None si el plazo es una fecha fija")
    plazo_texto: str = Field(description="Descripción del plazo (ej: '20 días naturales', '10 días hábiles', 'Hasta 21/12/2026')")
    accion_requerida: str = Field(description="Qué tiene que hacer el destinatario")
    consecuencias: str = Field(description="Qué pasa si no hace nada")
    opciones: list[str] = Field(default_factory=list, description="Lista de opciones que ofrece el documento")
    urgencia: Literal["alta", "media", "baja"] = Field(description="Solo puede ser 'alta', 'media' o 'baja'")


# Variable de entorno donde está la clave de cada proveedor
VARIABLES_CLAVE = {
    "OpenAI": "OPENAI_API_KEY",
    "Google Gemini": "GOOGLE_API_KEY",
    "DeepSeek": "DEEPSEEK_API_KEY",
}


st.title("Traductor de Burocracia")
st.markdown("Este es un chatbot enfocado para traducir un documento burocrático para facilitar su entendimiento")

st.info("⚠️ Herramienta orientativa: no sustituye el asesoramiento de un profesional.")


#BARRA LATERAL
with st.sidebar:
    st.header("⚙️ Configuración")
    proveedor = st.radio(
        label="Proveedor",
        options=["OpenAI", "Google Gemini", "DeepSeek"],
        index=2
    )

    if proveedor == "OpenAI":
        modelos_disponibles = ["gpt-4o-mini", "gpt-4o"]
    elif proveedor == "Google Gemini":
        modelos_disponibles = ["gemini-2.5-flash", "gemini-2.5-pro"]
    else:  # DeepSeek
        modelos_disponibles = ["deepseek-v4-flash", "deepseek-v4-pro"]

    modelo_seleccionado = st.selectbox(
        label="Modelo",
        options=modelos_disponibles,
        index=0
    )

    st.write("")

    temperatura = st.slider(
        label="Temperatura (explicación, chat y borrador)",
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


def obtener_modelo(proveedor: str, modelo: str, temp: float):
    variable = VARIABLES_CLAVE[proveedor]
    clave = os.getenv(variable, "").strip()
    if not clave:
        raise ClaveAusente(f"Falta la variable de entorno {variable} para usar {proveedor}.")

    if proveedor == "OpenAI":
        return ChatOpenAI(model=modelo, temperature=temp, api_key=clave)

    elif proveedor == "Google Gemini":
        return ChatGoogleGenerativeAI(model=modelo, temperature=temp, google_api_key=clave)

    elif proveedor == "DeepSeek":
        # DeepSeek usa el protocolo de OpenAI cambiando la URL base y la API Key
        return ChatOpenAI(
            model=modelo,
            temperature=temp,
            api_key=clave,
            base_url="https://api.deepseek.com"
        )


# MANTENER SESIÓN
for clave, valor_inicial in {
    "documento": "",
    "ficha": None,
    "explicacion": "",
    "error_explicacion": "",
    "nivel_usado": None,
    "historial": [],
    "texto_borrador": "",
}.items():
    if clave not in st.session_state:
        st.session_state[clave] = valor_inicial


# PANTALLA SUBIDA DE ARCHIVO
if st.session_state.ficha is None:
    archivo = st.file_uploader("Sube la notificación (.txt o .md)", type=["txt", "md"])
    texto_pegado = st.text_area("O pega aquí el texto de la notificación:", height=200)

    if st.button("🔍 Analizar notificación"):
        if archivo is not None:
            # Se prueba UTF-8 y, si falla, el formato antiguo de Windows (cp1252)
            contenido = archivo.getvalue()
            try:
                texto = contenido.decode("utf-8-sig").strip()
            except UnicodeDecodeError:
                texto = contenido.decode("cp1252").strip()
        else:
            texto = texto_pegado.strip()

        if not texto:
            st.warning("Sube un archivo o pega el texto antes de analizar.")
            st.stop()

        try:
            with st.spinner("Extrayendo datos..."):
                modelo_select = obtener_modelo(proveedor, modelo_seleccionado, temp=0.0)
                prompt_ficha = ChatPromptTemplate.from_messages([
                    ("system",
                     "Extrae los datos de esta notificación. No inventes datos; si algo no aparece, déjalo vacío. "
                     "El importe es solo lo que hay que pagar: si se mencionan cantidades pero no hay nada "
                     "que pagar, deja el importe vacío. "
                     "El plazo principal es el de la acción requerida o el del pago, no el plazo para recurrir. "
                     "Si el plazo se da en días, pon ese número en plazo_dias. "
                     "Si el plazo es una fecha concreta, escríbela en plazo_texto y deja plazo_dias vacío."),
                    ("human", "{doc}")
                ])
                cadena_ficha = prompt_ficha | modelo_select.with_structured_output(
                    CamposFicha, method="function_calling"
                )

                ficha = invocar(cadena_ficha, {"doc": texto})
                if ficha is None:
                    raise ValueError("El modelo no devolvió la ficha.")

                st.session_state.ficha = ficha
                st.session_state.documento = texto
        except Exception as e:
            st.error("Error al analizar el documento con la IA.")
            st.info(detalle_error(e))
            st.stop()

        # st.rerun() fuera del try
        st.rerun()

    st.stop()


# PESTAÑAS

with st.expander("📄 Ver documento original"):
    st.text(st.session_state.documento)

# El modelo de las pestañas también se crea dentro de un try (RF10).
# Si falla, modelo_actual vale None y cada pestaña desactiva sus botones.
try:
    modelo_actual = obtener_modelo(proveedor, modelo_seleccionado, temperatura)
except Exception as e:
    modelo_actual = None
    st.error("El proveedor seleccionado no está disponible.")
    st.info(detalle_error(e))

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
        modelo_actual,
        nivel_explicacion
    )

with tab3:
    PestanaChat().mostrar(
        st.session_state.documento,
        st.session_state.ficha,
        modelo_actual
    )

with tab4:
    PestanaBorrador().mostrar(
        st.session_state.documento,
        st.session_state.ficha,
        modelo_actual
    )
