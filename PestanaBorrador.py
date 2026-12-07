import streamlit as st
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from ErroresLLM import detalle_error, respuesta_en_streaming


class PestanaBorrador:

    def mostrar(self, documento, ficha, llm):
        st.write("Rellena tus datos y genera un escrito para responder a la notificación.")

        # Formulario: Streamlit no hace nada hasta que se pulsa el botón del final
        with st.form("formulario_borrador"):
            tipo_escrito = st.selectbox(
                "Tipo de escrito",
                ["Alegaciones", "Solicitud de aplazamiento", "Solicitud de ampliación de plazo", "Recurso de reposición"],
            )
            nombre = st.text_input("Nombre y apellidos").strip()
            dni = st.text_input("DNI").strip()
            domicilio = st.text_input("Domicilio").strip()
            motivos = st.text_area("Motivos (explica con tus palabras por qué presentas el escrito)").strip()

            generar = st.form_submit_button("✍️ Generar borrador", disabled=llm is None)

        # Si algún dato está vacío, ponemos un hueco entre corchetes para rellenarlo después
        if not nombre:
            nombre = "[NOMBRE Y APELLIDOS]"
        if not dni:
            dni = "[DNI]"
        if not domicilio:
            domicilio = "[DOMICILIO]"
        if not motivos:
            motivos = "[MOTIVOS]"

        # Plantilla del borrador
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Redactas escritos formales dirigidos a la Administración española. "
             "El escrito debe tener esta estructura: encabezado con los datos del interesado, "
             "un apartado EXPONE con los hechos y los motivos, y un apartado SOLICITA con lo que se pide. "
             "Cita la referencia del expediente si consta y usa [REFERENCIA] si falta. "
             "Copia tal cual los textos entre corchetes, como [DNI], sin inventar esos datos. "
             "Termina con lugar, fecha y firma como [LUGAR], [FECHA] y [FIRMA]."),
            ("human",
             "Tipo de escrito: {tipo}\n"
             "Nombre: {nombre}\n"
             "DNI: {dni}\n"
             "Domicilio: {domicilio}\n"
             "Motivos: {motivos}\n\n"
             "Datos de la notificación:\n{ficha}\n\n"
             "Documento original:\n{documento}"),
        ])

        # Solo llamamos al modelo cuando se pulsa el botón
        if generar and llm is not None:
            try:
                cadena = prompt | llm | StrOutputParser()
                texto = st.write_stream(respuesta_en_streaming(cadena, {
                    "tipo": tipo_escrito,
                    "nombre": nombre,
                    "dni": dni,
                    "domicilio": domicilio,
                    "motivos": motivos,
                    "ficha": ficha.model_dump_json(),
                    "documento": documento,
                }))
                # Guardamos el borrador para no perderlo al cambiar de pestaña
                st.session_state.borrador = texto

            except Exception as error:
                st.error("No se ha podido generar el borrador.")
                st.info(detalle_error(error))

        # Si ya hay un borrador guardado (y no lo acabamos de generar), lo enseñamos
        elif st.session_state.borrador:
            st.write(st.session_state.borrador)

        # Botón para descargar el borrador (mejora opcional M2)
        if st.session_state.borrador:
            st.download_button(
                "⬇️ Descargar borrador",
                data=st.session_state.borrador,
                file_name="borrador.txt",
            )
