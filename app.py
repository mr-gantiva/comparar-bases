"""
Punto de entrada principal de la aplicación web local "Comparar bases".

Este archivo crea el servidor Flask que corre únicamente en tu computador
(http://127.0.0.1:5000) para que los documentos nunca salgan de tu equipo.
"""

import logging
from flask import Flask, render_template, request

from comparador.errores import ErrorComparador
from comparador.lector_docx import leer_docx
from comparador.motor_diff import comparar_documentos
from comparador.validaciones import (
    validar_archivo_docx,
    validar_documento_no_vacio,
    validar_par_archivos_presentes,
)

# Configuramos el registro de eventos (log) en archivo local o consola si no hay permisos.
# Nunca guardamos el contenido de los documentos, solo eventos y errores técnicos.
try:
    logging.basicConfig(
        filename="registro.log",
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )
except OSError:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )


def crear_app() -> Flask:
    """
    Crea y configura la aplicación Flask.

    Usamos una función fábrica (factory) porque facilita probar la aplicación
    con pytest sin tener que levantar el servidor real.

    Devuelve:
        Flask: instancia configurada de la aplicación web.
    """
    app = Flask(__name__)

    # Limitamos el tamaño máximo de subida a 20 MB por seguridad y rendimiento.
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

    @app.errorhandler(413)
    def archivo_demasiado_grande(_error: Exception) -> tuple[str, int]:
        """Muestra un mensaje claro cuando la petición supera el límite de 20 MB."""
        return (
            render_template("inicio.html", error="El archivo supera el máximo de 20 MB."),
            413,
        )

    @app.route("/", methods=["GET"])
    def inicio() -> str:
        """
        Muestra la página principal con el formulario para subir los dos Word.

        Devuelve:
            str: HTML renderizado de la plantilla inicio.html.
        """
        return render_template("inicio.html")

    @app.route("/comparar", methods=["POST"])
    def comparar() -> str | tuple[str, int]:
        """
        Recibe los dos archivos .docx en memoria, los valida, los compara
        y muestra el resultado en pantalla dividida.
        """
        try:
            archivo_orig = request.files.get("archivo_original")
            archivo_comp = request.files.get("archivo_comparar")

            nombre_orig_raw = archivo_orig.filename if archivo_orig else ""
            nombre_comp_raw = archivo_comp.filename if archivo_comp else ""
            validar_par_archivos_presentes(nombre_orig_raw, nombre_comp_raw)

            # Leemos los bytes en memoria sin guardar archivos temporales en disco
            bytes_orig = archivo_orig.read()
            bytes_comp = archivo_comp.read()

            nombre_orig = validar_archivo_docx(nombre_orig_raw, bytes_orig)
            nombre_comp = validar_archivo_docx(nombre_comp_raw, bytes_comp)

            bloques_orig = leer_docx(bytes_orig, nombre_orig)
            bloques_comp = leer_docx(bytes_comp, nombre_comp)

            validar_documento_no_vacio(bloques_orig, nombre_orig)
            validar_documento_no_vacio(bloques_comp, nombre_comp)

            ignorar_mayusculas = request.form.get("ignorar_mayusculas") == "on"
            ignorar_espacios = request.form.get("ignorar_espacios") == "on"

            resultado = comparar_documentos(
                bloques_orig,
                bloques_comp,
                ignorar_mayusculas=ignorar_mayusculas,
                ignorar_espacios=ignorar_espacios,
            )
            son_identicos = (
                resultado.resumen.parrafos_agregados == 0
                and resultado.resumen.parrafos_eliminados == 0
                and resultado.resumen.parrafos_modificados == 0
            )

            return render_template(
                "resultado.html",
                nombre_original=nombre_orig,
                nombre_nuevo=nombre_comp,
                resultado=resultado,
                son_identicos=son_identicos,
            )

        except ErrorComparador as exc:
            # Errores esperados de validación o lectura: los mostramos al usuario
            return render_template("inicio.html", error=str(exc)), 400
        except Exception:
            # Cualquier otro fallo se registra en el log sin exponer detalles técnicos
            logging.exception("Error inesperado al comparar documentos.")
            return (
                render_template(
                    "inicio.html",
                    error="Ocurrió un error inesperado. Revisa el archivo registro.log.",
                ),
                500,
            )

    return app


# Creamos la instancia que usará el servidor al ejecutar `python app.py`.
app = crear_app()

if __name__ == "__main__":
    import os

    # ¿Desde dónde se puede abrir la app?
    # - Por defecto usamos "127.0.0.1": SOLO este computador puede abrirla (lo más seguro).
    # - Si el archivo "iniciar_red.bat" define la variable COMPARAR_HOST="0.0.0.0",
    #   el servidor escucha en todas las tarjetas de red, y otros computadores
    #   de la MISMA red (misma oficina / mismo wifi) pueden entrar con la IP de este equipo.
    host = os.environ.get("COMPARAR_HOST", "127.0.0.1")

    # El puerto también se puede cambiar con COMPARAR_PUERTO (por defecto 5000).
    # Validamos que sea un número para no arrancar con un valor inválido.
    texto_puerto = os.environ.get("COMPARAR_PUERTO", "5000")
    if not texto_puerto.isdigit():
        logging.warning("COMPARAR_PUERTO inválido (%s); se usará 5000.", texto_puerto)
        texto_puerto = "5000"
    puerto = int(texto_puerto)

    # debug=False siempre: el modo debug permite ejecutar código desde el navegador,
    # lo que sería peligroso si otros computadores pueden acceder.
    logging.info("Iniciando servidor en http://%s:%s", host, puerto)
    app.run(host=host, port=puerto, debug=False)
