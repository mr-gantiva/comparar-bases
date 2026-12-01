"""
Pruebas automáticas para el lector de Word (`comparador/lector_docx.py`).
"""

import pytest

from comparador.errores import ErrorLecturaDocx
from comparador.lector_docx import leer_docx


def test_lee_parrafos_en_orden(crear_docx_en_memoria) -> None:
    """Verifica que los párrafos se lean en el mismo orden en que fueron escritos."""
    contenido = crear_docx_en_memoria([
        ("parrafo", "Cláusula primera"),
        ("parrafo", "Cláusula segunda"),
        ("parrafo", "Cláusula tercera"),
    ])

    bloques = leer_docx(contenido, "orden.docx")

    assert [b.texto for b in bloques] == [
        "Cláusula primera",
        "Cláusula segunda",
        "Cláusula tercera",
    ]
    assert [b.numero for b in bloques] == [1, 2, 3]


def test_lee_tablas_intercaladas_en_posicion_correcta(crear_docx_en_memoria) -> None:
    """
    Verifica que una tabla entre dos párrafos aparezca exactamente en medio,
    con la etiqueta [Tabla N, fila F, col C] en cada celda.
    """
    contenido = crear_docx_en_memoria([
        ("parrafo", "Antes de la tabla"),
        ("tabla", [["Ítem", "Monto"], ["1", "$100"]]),
        ("parrafo", "Después de la tabla"),
    ])

    bloques = leer_docx(contenido, "con_tabla.docx")

    assert [b.texto for b in bloques] == [
        "Antes de la tabla",
        "[Tabla 1, fila 1, col 1] Ítem",
        "[Tabla 1, fila 1, col 2] Monto",
        "[Tabla 1, fila 2, col 1] 1",
        "[Tabla 1, fila 2, col 2] $100",
        "Después de la tabla",
    ]
    assert bloques[0].es_tabla is False
    assert bloques[1].es_tabla is True
    assert bloques[-1].es_tabla is False


def test_ignora_parrafos_vacios_sin_romper_numeracion(crear_docx_en_memoria) -> None:
    """
    Los párrafos vacíos no deben aparecer en la salida, pero sí deben contar
    para mantener la numeración real del documento.
    """
    contenido = crear_docx_en_memoria([
        ("parrafo", "Párrafo uno"),
        ("parrafo", "   "),
        ("parrafo", ""),
        ("parrafo", "Párrafo cuatro"),
    ])

    bloques = leer_docx(contenido, "vacios.docx")

    assert len(bloques) == 2
    assert bloques[0].numero == 1
    assert bloques[0].texto == "Párrafo uno"
    assert bloques[1].numero == 4
    assert bloques[1].texto == "Párrafo cuatro"


def test_maneja_tildes_enie_y_emojis(crear_docx_en_memoria) -> None:
    """El lector no debe romperse con caracteres especiales del español ni emojis."""
    texto_especial = "Licitación pública año 2026: revisión 📄✅"
    contenido = crear_docx_en_memoria([("parrafo", texto_especial)])

    bloques = leer_docx(contenido, "especial.docx")

    assert len(bloques) == 1
    assert bloques[0].texto == texto_especial


def test_rechaza_docx_corrupto() -> None:
    """Si un archivo tiene cabecera ZIP pero está dañado, debe lanzar ErrorLecturaDocx."""
    docx_corrupto = b"PK\x03\x04archivo_zip_roto"
    with pytest.raises(ErrorLecturaDocx, match="No se pudo leer roto.docx"):
        leer_docx(docx_corrupto, "roto.docx")
