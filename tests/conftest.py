"""
Configuración de pruebas automáticas (fixtures de pytest).

Aquí definimos el cliente de pruebas de Flask y una función auxiliar
para generar archivos .docx reales en memoria usando python-docx.
"""

import io
from typing import Callable

from docx import Document
from flask.testing import FlaskClient
import pytest

from app import crear_app


@pytest.fixture
def cliente() -> FlaskClient:
    """
    Crea un cliente de pruebas de Flask para simular peticiones HTTP
    sin necesidad de abrir un navegador ni levantar el servidor.

    Devuelve:
        FlaskClient: cliente listo para hacer peticiones en los tests.
    """
    app = crear_app()
    # Activamos TESTING para que Flask muestre errores reales durante las pruebas
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def crear_docx_en_memoria() -> Callable[[list[tuple[str, object]]], bytes]:
    """
    Devuelve una función que construye un archivo .docx en memoria (bytes).

    Uso:
        contenido = crear_docx_en_memoria([
            ("parrafo", "Primer párrafo"),
            ("tabla", [["A", "B"], ["C", "D"]]),
        ])
    """

    def _construir(elementos: list[tuple[str, object]]) -> bytes:
        documento = Document()
        for tipo, valor in elementos:
            if tipo == "parrafo":
                documento.add_paragraph(str(valor))
            elif tipo == "tabla":
                filas = valor  # lista de listas de strings
                tabla = documento.add_table(rows=len(filas), cols=len(filas[0]))
                for idx_fila, fila in enumerate(filas):
                    for idx_col, texto_celda in enumerate(fila):
                        tabla.cell(idx_fila, idx_col).text = texto_celda

        buffer = io.BytesIO()
        documento.save(buffer)
        return buffer.getvalue()

    return _construir
