import streamlit as st
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser

from ErroresLLM import detalle_error, respuesta_en_streaming


class PestanaChat:

    def mostrar(self, documento, ficha, llm):
        # Plantilla del chat:
        # - system: las instrucciones, con el documento y la ficha como contexto
        # - MessagesPlaceholder: aquí se mete el historial de la conversación
        # - human: la pregunta nueva del usuario
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Eres un asistente que resuelve dudas sobre una notificación administrativa. "
             "Responde en lenguaje sencillo y SOLO con la información del documento. "
             "Si la respuesta no está en el documento, dilo claramente.\n\n"
             "Documento:\n{documento}\n\n"
             "Datos extraídos:\n{ficha}"),
            MessagesPlaceholder("historial"),
            ("human", "{pregunta}"),
        ])

        # Enseñamos los mensajes anteriores de la conversación
        for mensaje in st.session_state.historial:
            if isinstance(mensaje, HumanMessage):
                with st.chat_message("user"):
                    st.write(mensaje.content)
            else:
                with st.chat_message("assistant"):
                    st.write(mensaje.content)

        # Caja para escribir la pregunta
        pregunta = st.chat_input("Pregunta lo que quieras sobre la notificación", disabled=llm is None)

        # Si el usuario no ha escrito nada, no hacemos nada más
        if not pregunta or llm is None:
            return

        # Mostramos la pregunta en pantalla
        with st.chat_message("user"):
            st.write(pregunta)

        # Pedimos la respuesta y la mostramos mientras se escribe (streaming)
        try:
            cadena = prompt | llm | StrOutputParser()
            with st.chat_message("assistant"):
                respuesta = st.write_stream(respuesta_en_streaming(cadena, {
                    "documento": documento,
                    "ficha": ficha.model_dump_json(),
                    "historial": st.session_state.historial,
                    "pregunta": pregunta,
                }))

            # Guardamos la pregunta y la respuesta en el historial DESPUÉS de llamar al modelo
            # (si la guardáramos antes, el modelo recibiría la pregunta dos veces)
            st.session_state.historial.append(HumanMessage(content=pregunta))
            st.session_state.historial.append(AIMessage(content=respuesta))

        except Exception as error:
            st.error("No se ha podido responder a la pregunta.")
            st.info(detalle_error(error))