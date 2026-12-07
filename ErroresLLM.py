from time import sleep


class ClaveAusente(ValueError):
    pass


ERRORES_TRANSITORIOS = {408, 500, 502, 503, 504}


def codigo_http(error):
    while error is not None:
        if isinstance(error, TimeoutError):
            return 408
        for atributo in ("status_code", "code"):
            codigo = getattr(error, atributo, None)
            if isinstance(codigo, int):
                return codigo
        error = error.__cause__


def detalle_error(error):
    if isinstance(error, ClaveAusente):
        return str(error)

    codigo = codigo_http(error)
    if codigo in ERRORES_TRANSITORIOS:
        return f"El proveedor no está disponible temporalmente (HTTP {codigo}). Vuelve a intentarlo."

    return {
        400: "Revisa la clave y la configuración del modelo seleccionado.",
        401: "Revisa la clave del proveedor seleccionado.",
        403: "La clave no tiene permiso para esta operación.",
        404: "Comprueba que el modelo seleccionado esté disponible para tu proyecto.",
        429: "Revisa la cuota, el saldo o el límite de peticiones del proveedor.",
    }.get(codigo, "Revisa el proveedor y el modelo seleccionados antes de volver a intentarlo.")


def invocar(cadena, variables):
    try:
        return cadena.invoke(variables)
    except Exception as error:
        if codigo_http(error) not in ERRORES_TRANSITORIOS:
            raise
        sleep(1)
    return cadena.invoke(variables)


def respuesta_en_streaming(cadena, variables):
    for intento in range(2):
        emitido = False
        try:
            for fragmento in cadena.stream(variables):
                if fragmento:
                    emitido = True
                    yield fragmento
            if not emitido:
                raise ValueError("El modelo devolvió una respuesta vacía.")
            return
        except Exception as error:
            if emitido or intento == 1 or codigo_http(error) not in ERRORES_TRANSITORIOS:
                raise
            sleep(1)
