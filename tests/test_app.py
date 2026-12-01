"""
Pruebas automáticas para las rutas principales de la aplicación Flask.
"""

import io

from flask.testing import FlaskClient


def test_pagina_inicio_responde_200(cliente: FlaskClient) -> None:
    """
    Verifica que la ruta principal ('/') cargue correctamente (código HTTP 200)
    y muestre el título esperado de la aplicación.
    """
    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "Comparar bases" in html
    assert "Documento original" in html
    assert "Documento a comparar" in html


def test_comparar_sin_archivos_muestra_error(cliente: FlaskClient) -> None:
    """Enviar POST /comparar sin archivos debe devolver mensaje claro en español y no caer."""
    respuesta = cliente.post("/comparar", data={})

    assert respuesta.status_code == 400
    html = respuesta.data.decode("utf-8")
    assert "Debes seleccionar el documento original y el documento a comparar." in html


def test_comparar_dos_docx_validos_muestra_diferencias(
    cliente: FlaskClient,
    crear_docx_en_memoria,
) -> None:
    """Compara dos .docx válidos y verifica que aparezcan las marcas de eliminado y agregado."""
    doc_orig = crear_docx_en_memoria([("parrafo", "El plazo será de diez días.")])
    doc_nuevo = crear_docx_en_memoria([("parrafo", "El plazo será de veinte días.")])

    respuesta = cliente.post(
        "/comparar",
        data={
            "archivo_original": (io.BytesIO(doc_orig), "v1.docx"),
            "archivo_comparar": (io.BytesIO(doc_nuevo), "v2.docx"),
        },
        content_type="multipart/form-data",
    )

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "texto-eliminado" in html
    assert "texto-agregado" in html
    assert "diez" in html
    assert "veinte" in html


def test_comparar_escapa_html_peligroso(
    cliente: FlaskClient,
    crear_docx_en_memoria,
) -> None:
    """El texto con etiquetas <script> dentro del Word debe aparecer escapado en el HTML."""
    doc_orig = crear_docx_en_memoria([("parrafo", "Texto normal")])
    doc_nuevo = crear_docx_en_memoria([("parrafo", "<script>alert('xss')</script>")])

    respuesta = cliente.post(
        "/comparar",
        data={
            "archivo_original": (io.BytesIO(doc_orig), "v1.docx"),
            "archivo_comparar": (io.BytesIO(doc_nuevo), "v2.docx"),
        },
        content_type="multipart/form-data",
    )

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "<script>alert('xss')</script>" not in html
    assert "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;" in html


def test_comparar_documentos_identicos_muestra_mensaje(
    cliente: FlaskClient,
    crear_docx_en_memoria,
) -> None:
    """Si ambos archivos tienen el mismo texto, debe mostrar 'Los documentos son idénticos'."""
    doc = crear_docx_en_memoria([("parrafo", "Cláusula única sin cambios.")])

    respuesta = cliente.post(
        "/comparar",
        data={
            "archivo_original": (io.BytesIO(doc), "igual1.docx"),
            "archivo_comparar": (io.BytesIO(doc), "igual2.docx"),
        },
        content_type="multipart/form-data",
    )

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "Los documentos son idénticos" in html


def test_comparar_con_opciones_ignorar(
    cliente: FlaskClient,
    crear_docx_en_memoria,
) -> None:
    """
    Si se activan las opciones de ignorar mayúsculas y espacios extra,
    dos documentos que solo difieren en eso deben considerarse idénticos.
    """
    doc_orig = crear_docx_en_memoria([("parrafo", "Cláusula   Primera")])
    doc_nuevo = crear_docx_en_memoria([("parrafo", "cláusula primera")])

    respuesta = cliente.post(
        "/comparar",
        data={
            "archivo_original": (io.BytesIO(doc_orig), "v1.docx"),
            "archivo_comparar": (io.BytesIO(doc_nuevo), "v2.docx"),
            "ignorar_mayusculas": "on",
            "ignorar_espacios": "on",
        },
        content_type="multipart/form-data",
    )

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "Los documentos son idénticos" in html


def test_resultado_incluye_controles_extra(
    cliente: FlaskClient,
    crear_docx_en_memoria,
) -> None:
    """Verifica que la pantalla de resultado incluya 'Mostrar solo cambios' y 'Descargar informe HTML'."""
    doc_orig = crear_docx_en_memoria([("parrafo", "Texto uno")])
    doc_nuevo = crear_docx_en_memoria([("parrafo", "Texto dos")])

    respuesta = cliente.post(
        "/comparar",
        data={
            "archivo_original": (io.BytesIO(doc_orig), "v1.docx"),
            "archivo_comparar": (io.BytesIO(doc_nuevo), "v2.docx"),
        },
        content_type="multipart/form-data",
    )

    assert respuesta.status_code == 200
    html = respuesta.data.decode("utf-8")
    assert "Mostrar solo cambios" in html
    assert "Descargar informe HTML" in html
