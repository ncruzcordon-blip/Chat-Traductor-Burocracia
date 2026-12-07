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
from ErroresLLM import ClaveAusente, detalle_error, invocar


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


MODELOS = {
    "OpenAI": ["gpt-4o-mini", "gpt-4o"],
    "Google Gemini": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"],
    "DeepSeek": ["deepseek-v4-flash", "deepseek-v4-pro"],
}

VARIABLES_CLAVE = {
    "OpenAI": ("OPENAI_API_KEY",),
    "Google Gemini": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "DeepSeek": ("DEEPSEEK_API_KEY",),
}


def leer_clave(proveedor: str) -> str:
    for variable in VARIABLES_CLAVE[proveedor]:
        clave = os.getenv(variable, "").strip()
        if clave:
            return clave
    return ""


def obtener_llm(proveedor: str, modelo: str, temp: float):
    clave = leer_clave(proveedor)
    if not clave:
        variables = " o ".join(VARIABLES_CLAVE[proveedor])
        raise ClaveAusente(f"Configura {variables} para usar {proveedor}.")

    if proveedor == "Google Gemini":
        parametros = {"model": modelo, "google_api_key": clave, "timeout": 25, "max_retries": 1}
        if modelo != "gemini-3.5-flash-lite":
            parametros["temperature"] = temp
        return ChatGoogleGenerativeAI(**parametros)

    parametros = {"model": modelo, "api_key": clave, "temperature": temp, "timeout": 25, "max_retries": 0}
    if proveedor == "DeepSeek":
        parametros["base_url"] = "https://api.deepseek.com"
    return ChatOpenAI(**parametros)


def leer_texto(archivo, texto_pegado: str) -> str:
    if archivo is None:
        return texto_pegado.strip()

    contenido = archivo.getvalue()
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("cp1252")
    return texto.strip() or texto_pegado.strip()


st.title("Traductor de Burocracia")
st.markdown("Este es un chatbot enfocado para traducir un documento burocrático para facilitar su entendimiento")

# CAMBIO: aviso de uso responsable (lo pide la práctica)
st.info("⚠️ Herramienta orientativa: no sustituye el asesoramiento de un profesional.")

with st.sidebar:
    st.header("⚙️ Configuración")
    proveedores = list(MODELOS)
    proveedor_inicial = next((p for p in proveedores if leer_clave(p)), proveedores[0])
    proveedor = st.radio(
        label="Proveedor",
        options=proveedores,
        index=proveedores.index(proveedor_inicial),
    )

    modelo_seleccionado = st.selectbox("Modelo", MODELOS[proveedor])
    temperatura_fija = modelo_seleccionado == "gemini-3.5-flash-lite"

    st.write("")

    temperatura = st.slider(
        label="Temperatura (explicación, chat y borrador)",
        min_value=0.0,
        max_value=1.0,
        value=0.4,
        step=0.1,
        disabled=temperatura_fija,
    )
    if temperatura_fija:
        st.caption("Este modelo de Gemini usa una temperatura fija.")

    nivel_explicacion = st.selectbox(
        label="Nivel de explicación",
        options=["Bajo", "Medio", "Alto"],
        index=1
    )

    if st.button("🔄 Analizar otra notificación", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# MANTENER SESIÓN
for clave, valor_inicial in {
    "documento": "",
    "ficha": None,
    "explicacion": "",
    "error_explicacion": "",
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
        try:
            texto = leer_texto(archivo, texto_pegado)
        except UnicodeDecodeError:
            st.error("No se ha podido leer el archivo.")
            st.info("Guárdalo en UTF-8 o pega el texto de la notificación.")
            st.stop()

        if not texto:
            st.warning("Sube un archivo o pega el texto antes de analizar.")
            st.stop()

        try:
            with st.spinner("Extrayendo datos de la notificación..."):
                llm_cero = obtener_llm(proveedor, modelo_seleccionado, temp=0.0)
                prompt_ficha = ChatPromptTemplate.from_messages([
                    ("system",
                     "Extrae los datos de esta notificación sin inventar datos. "
                     "Deja vacíos los campos opcionales que no se indiquen y usa 'No indicado' "
                     "si falta un dato de texto obligatorio. "
                     "Distingue el importe a pagar de otras cantidades mencionadas. "
                     "Usa el plazo de la acción requerida o del pago como plazo principal. "
                     "Si el plazo se expresa en días, rellena plazo_dias con ese número. "
                     "Si solo se indica una fecha límite, escríbela en plazo_texto y deja plazo_dias vacío."),
                    ("human", "{doc}")
                ])
                # CAMBIO: method="function_calling" para que DeepSeek devuelva bien la ficha
                cadena_ficha = prompt_ficha | llm_cero.with_structured_output(
                    FichaNotificacion, method="function_calling"
                )

                ficha = invocar(cadena_ficha, {"doc": texto})
                if ficha is None:
                    raise ValueError("El modelo no devolvió una ficha.")
                st.session_state.ficha = ficha
                st.session_state.documento = texto
        except Exception as error:
            st.error("Error al analizar el documento con la IA.")
            st.info(detalle_error(error))
            st.stop()

        # CAMBIO: st.rerun() fuera del try
        st.rerun()

    st.stop()


# PESTAÑAS

with st.expander("📄 Ver documento original"):
    st.text(st.session_state.documento)

try:
    llm_actual = obtener_llm(proveedor, modelo_seleccionado, temperatura)
except Exception as error:
    llm_actual = None
    st.error("El proveedor seleccionado no está disponible.")
    st.info(detalle_error(error))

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