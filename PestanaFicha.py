import streamlit as st


class PestanaFicha:

    def mostrar(self, ficha):
        # Título: qué tipo de trámite es y quién lo envía
        st.subheader(ficha.tipo_tramite)
        st.write("Enviado por:", ficha.organismo)

        # Aviso de color según la urgencia
        if ficha.urgencia == "alta":
            st.error("Urgencia ALTA")
        elif ficha.urgencia == "media":
            st.warning("Urgencia MEDIA")
        else:
            st.success("Urgencia BAJA")

        # Resumen en una frase
        st.write("**Resumen:**", ficha.resumen)

        # Tres columnas con los datos más importantes
        col1, col2, col3 = st.columns(3)

        # Columna 1: el importe (si no hay, se pone "Nada que pagar")
        if ficha.importe is None:
            col1.metric("Importe", "Nada que pagar")
        else:
            col1.metric("Importe", f"{ficha.importe} €")

        # Si hay descuento por pronto pago, se muestra debajo
        if ficha.importe_reducido is not None:
            col1.write(f"Con descuento: {ficha.importe_reducido} €")

        # Columna 2: el plazo
        col2.metric("Plazo", ficha.plazo_texto)

        # Columna 3: la fecha de notificación (si no hay, se pone un guion)
        if ficha.fecha_notificacion is None:
            col3.metric("Fecha", "-")
        else:
            col3.metric("Fecha", ficha.fecha_notificacion)

        # Referencia del expediente
        if ficha.referencia is None:
            st.write("**Referencia:** No indicada")
        else:
            st.write("**Referencia:**", ficha.referencia)

        # Qué hay que hacer y qué pasa si no se hace
        st.write("**Qué tienes que hacer:**", ficha.accion_requerida)
        st.write("**Qué pasa si no haces nada:**", ficha.consecuencias)

        # Lista de opciones, una por línea
        st.write("**Opciones:**")
        for opcion in ficha.opciones:
            st.write("-", opcion)