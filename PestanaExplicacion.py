import streamlit as st
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from ErroresLLM import detalle_error, respuesta_en_streaming


class PestanaExplicacion:

    def mostrar(self, documento, ficha, llm, nivel):
        st.write("Nivel de explicación:", nivel)

        estado = st.session_state
        if estado.nivel_usado != nivel:
            if llm is None:
                return

            estado.nivel_usado = nivel
            estado.explicacion = ""
            estado.error_explicacion = ""
            try:
                estado.explicacion = self._generar(documento, ficha, llm, nivel)
            except Exception as error:
                estado.error_explicacion = detalle_error(error)
        elif estado.explicacion:
            st.write(estado.explicacion)

        if estado.error_explicacion:
            st.error("No se ha podido generar la explicación.")
            st.info(estado.error_explicacion)
            st.button(
                "Reintentar explicación",
                disabled=llm is None,
                on_click=estado.update,
                kwargs={"nivel_usado": None},
            )

    def _generar(self, documento, ficha, llm, nivel):
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Explica esta notificación administrativa en lenguaje llano, "
             "para alguien que no sabe de leyes. "
             "Usa solo la información del documento, no inventes nada. "
             "Nivel de detalle: {nivel} (Bajo = muy corto y sencillo, "
             "Medio = normal, Alto = con todos los detalles)."),
            ("human", "Documento:\n{documento}\n\nDatos extraídos:\n{ficha}"),
        ])

        cadena = prompt | llm | StrOutputParser()
        return st.write_stream(respuesta_en_streaming(cadena, {
            "nivel": nivel,
            "documento": documento,
            "ficha": ficha.model_dump_json(),
        }))
