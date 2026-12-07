# Traductor de burocracia

Aplicación de Streamlit que convierte una notificación en una ficha, una explicación en lenguaje llano, un chat con contexto y un borrador de respuesta.

## Ejecución

Desde la carpeta del proyecto, en PowerShell, crea un entorno virtual e instala las dependencias de la práctica.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run traductor_burocracia.py
```

Antes de analizar, configura la variable de entorno de tu proveedor. La barra lateral selecciona inicialmente un proveedor con clave. Puedes cambiarlo desde el selector.

| Proveedor | Variable de entorno | Modelos de la app |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4o` |
| Google Gemini | `GOOGLE_API_KEY` o `GEMINI_API_KEY` | `gemini-3.1-flash-lite`, `gemini-3.5-flash-lite` |
| DeepSeek | `DEEPSEEK_API_KEY` | `deepseek-v4-flash`, `deepseek-v4-pro` |

Gemini 3.1 Flash-Lite admite el deslizador de temperatura. Gemini 3.5 Flash-Lite usa la temperatura fija de Google y el control se desactiva al seleccionarlo.

## Notificaciones de prueba

| Archivo | Datos que deben aparecer en la ficha |
| --- | --- |
| [Multa de tráfico](notificaciones/01_multa_trafico.txt) | `46-2026-0784512-3`, 300,00 €, 150,00 € con reducción y 20 días naturales |
| [Requerimiento de Hacienda](notificaciones/02_requerimiento_hacienda.txt) | `2026GRC4600123456Z`, importe vacío y 10 días hábiles |
| [Liquidación del IBI](notificaciones/03_liquidacion_ibi.txt) | `LIQ-IBI-2026/004587`, 412,39 € y fecha límite de pago del 21/12/2026 |

Los tres documentos son ficticios y proceden del Anexo A del enunciado.

## Resultado de las pruebas

En una instalación limpia de LangChain 0.3, `gemini-3.1-flash-lite` extrajo correctamente los datos esperados de las tres notificaciones y generó sus explicaciones. Con la multa se comprobó que el chat recuerda el contexto del pago reducido, se ciñe al documento y permite generar un borrador con la referencia, el marcador `[DNI]` y el enlace de descarga. También se verificó la extracción estructurada con `gemini-3.5-flash-lite` en una prueba aparte.

Las pruebas controladas cubrieron las entradas vacías, la lectura de UTF-8 y Windows-1252, el reinicio, los cambios de configuración, la ausencia de credenciales y los errores temporales del proveedor. Las llamadas reales de OpenAI y DeepSeek quedan pendientes de sus claves.

## Mejora opcional implementada

La pestaña **Borrador de respuesta** permite descargar el escrito como `borrador.txt`.

## Salida estructurada (apartado 5.1)

1. **¿Qué es Pydantic?** Valida datos según las anotaciones de tipos de una clase que hereda de `BaseModel`. El modelo de la app, `FichaNotificacion`, añade descripciones con `Field(description=...)` para explicar qué debe extraer el LLM en cada campo.
2. **¿Qué hace `with_structured_output(MiClase)`?** Devuelve un componente de LangChain que se puede encadenar con `|`. Con un esquema Pydantic, `invoke()` devuelve una instancia validada de la clase si la respuesta se ajusta al esquema.
3. **¿Cómo se indica un campo opcional?** Por ejemplo, `referencia: str | None = None` acepta texto o `None` y usa `None` si se omite el campo.
4. **¿Funciona igual con ambos proveedores?** La interfaz de LangChain es común a `ChatOpenAI` y `ChatGoogleGenerativeAI`. Los métodos de salida estructurada disponibles dependen del proveedor, el modelo y la versión de su integración. La app solicita `method="function_calling"` para la ficha.
5. **¿Tiene sentido el streaming de la ficha?** La salida estructurada puede admitir resultados parciales según la integración. Aquí se usa `invoke()` porque las pestañas necesitan la ficha completa y validada. Los textos de explicación, chat y borrador sí se muestran en streaming.
6. **¿Cómo se pasa la ficha a otros prompts?** `ficha.model_dump_json()` la convierte en una cadena JSON que se pasa como valor de la variable `ficha` en la plantilla.
