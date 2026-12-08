import streamlit as st
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from ErroresLLM import detalle_error, respuesta_en_streaming


class PestanaBorrador:

    def mostrar(self, documento, ficha, llm):
        # Formulario: no hace nada hasta pulsar el botón
        with st.form("formulario_borrador"):
            tipo = st.selectbox("Tipo de escrito", ["Alegaciones", "Aplazamiento", "Ampliación de plazo"])
            nombre = st.text_input("Nombre").strip()
            dni = st.text_input("DNI").strip()
            domicilio = st.text_input("Domicilio").strip()
            motivos = st.text_area("Motivos").strip()
            # Si no hay modelo (por ejemplo, falta la clave), el botón se desactiva
            generar = st.form_submit_button("Generar borrador", disabled=llm is None)


        # Si un dato está vacío, se deja un hueco entre corchetes
        if not nombre:
            nombre = "[NOMBRE]"
        if not dni:
            dni = "[DNI]"
        if not domicilio:
            domicilio = "[DOMICILIO]"
        if not motivos:
            motivos = "[MOTIVOS]"

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Redacta un escrito formal para la Administración con dos apartados: "
             "EXPONE y SOLICITA. Cita la referencia del expediente. "
             "Deja tal cual los textos entre corchetes, como [DNI]."),
            ("human",
             "Tipo: {tipo}\nNombre: {nombre}\nDNI: {dni}\n"
             "Domicilio: {domicilio}\nMotivos: {motivos}\n\n"
             "Ficha:\n{ficha}\n\nDocumento:\n{documento}"),
        ])

        # Solo se llama al modelo al pulsar el botón y si hay modelo
        if generar and llm is not None:
            try:
                cadena = prompt | llm | StrOutputParser()
                st.session_state["texto_borrador"] = st.write_stream(respuesta_en_streaming(cadena, {

                    "tipo": tipo, "nombre": nombre, "dni": dni,
                    "domicilio": domicilio, "motivos": motivos,
                    "ficha": ficha.model_dump_json(), "documento": documento,
                }))
            except Exception as e:
                st.error("No se ha podido generar el borrador.")
                st.info(detalle_error(e))

        # .get() devuelve "" si la clave no existe
                st.info(f"Detalle: {e}")

        # .get() devuelve "" si la clave no existe, así no hace falta crearla antes
        texto = st.session_state.get("texto_borrador", "")

        # Si ya había un borrador, se enseña sin volver a generarlo
        if texto and not generar:
            st.write(texto)

        # Botón para descargarlo (mejora M2)
        if texto:
            st.download_button("Descargar borrador", texto, "borrador.txt")
            st.download_button("Descargar borrador", texto, "borrador.txt")
