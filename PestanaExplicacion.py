import streamlit as st
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class PestanaExplicacion:

    def mostrar(self, documento, ficha, llm, nivel):
        st.write("Nivel de explicación:", nivel)

        # Si ya tenemos una explicación hecha con este mismo nivel,
        # la enseñamos y terminamos (así no gastamos saldo otra vez)
        if st.session_state.nivel_usado == nivel:
            st.write(st.session_state.explicacion)
            return

        # Plantilla del prompt: {nivel}, {documento} y {ficha} se rellenan después
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Explica esta notificación administrativa en lenguaje llano, "
             "para alguien que no sabe de leyes. "
             "Usa solo la información del documento, no inventes nada. "
             "Nivel de detalle: {nivel} (Bajo = muy corto y sencillo, "
             "Medio = normal, Alto = con todos los detalles)."),
            ("human", "Documento:\n{documento}\n\nDatos extraídos:\n{ficha}"),
        ])

        # Cadena LCEL: plantilla -> modelo -> texto
        cadena = prompt | llm | StrOutputParser()

        try:
            # Pedimos la explicación y la vamos mostrando mientras se escribe (streaming)
            texto = st.write_stream(cadena.stream({
                "nivel": nivel,
                "documento": documento,
                "ficha": ficha.model_dump_json(),
            }))

            # Guardamos la explicación y el nivel con el que se hizo
            st.session_state.explicacion = texto
            st.session_state.nivel_usado = nivel

        except Exception as e:
            st.error("No se ha podido generar la explicación.")
            st.info(f"Detalle: {e}")