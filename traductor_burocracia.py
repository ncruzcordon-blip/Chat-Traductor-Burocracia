import os

from langchain_openai import ChatOpenAI
import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate
import pydantic as pd

st.title("Traductor de Burocracia")
st.markdown("Este es un chatbot enfocado para traducir un documento burocrático para facilitar su entendimiento")

with st.sidebar:
    st.header("⚙️ Configuración")
    proveedor= st.radio(
        label="Proveedor",
        options=["Open AI", "Google Gemini", "Depseek"],
        index=0
    )

    if proveedor == "Open AI":
        modelos_disponibles=["gpt-4o-mini", "gpt-4o", "o1-preview"]
    elif proveedor == "Google Gemini":
        modelos_disponibles = ["gemini-2.5-flash", "gemini-2.5-pro"]
    else:  # DeepSeek
        modelos_disponibles = ["deepseek-chat", "deepseek-reasoner"]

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




