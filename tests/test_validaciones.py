"""
Pruebas automáticas para el módulo de validaciones (`comparador/validaciones.py`).
"""

import pytest

from comparador.errores import ErrorValidacionArchivo
from comparador.validaciones import (
    CABECERA_OLE,
    validar_archivo_docx,
    validar_documento_no_vacio,
    validar_par_archivos_presentes,
)


def test_rechaza_extensiones_invalidas() -> None:
    """Verifica que se rechacen archivos .txt, .pdf y .doc con mensajes claros."""
    with pytest.raises(ErrorValidacionArchivo, match="Solo se aceptan archivos Word .docx"):
        validar_archivo_docx("notas.txt", b"hola")

    with pytest.raises(ErrorValidacionArchivo, match="Solo se aceptan archivos Word .docx"):
        validar_archivo_docx("contrato.PDF", b"%PDF-1.4")

    with pytest.raises(ErrorValidacionArchivo, match="Word 97-2003"):
        validar_archivo_docx("antiguo.doc", b"contenido")


def test_rechaza_archivo_renombrado_no_docx() -> None:
    """Un archivo de texto renombrado a .docx no tiene firma ZIP y debe fallar."""
    with pytest.raises(ErrorValidacionArchivo, match="no es un Word válido o está dañado"):
        validar_archivo_docx("falso.docx", b"Esto es texto plano, no un zip")


def test_rechaza_archivo_protegido_con_contrasena() -> None:
    """Un archivo con cabecera OLE (D0 CF 11 E0) se detecta como protegido con contraseña."""
    contenido_ole = CABECERA_OLE + b"\x00" * 32
    with pytest.raises(ErrorValidacionArchivo, match="protegido con contraseña"):
        validar_archivo_docx("protegido.docx", contenido_ole)


def test_rechaza_archivo_demasiado_grande() -> None:
    """Si el archivo supera el límite configurado debe lanzar ErrorValidacionArchivo."""
    contenido_falso = b"PK\x03\x04" + b"a" * 200
    with pytest.raises(ErrorValidacionArchivo, match="supera el máximo de 20 MB"):
        validar_archivo_docx("grande.docx", contenido_falso, tamano_maximo=100)


def test_acepta_docx_valido(crear_docx_en_memoria) -> None:
    """Un .docx real generado con python-docx debe pasar la validación."""
    contenido = crear_docx_en_memoria([("parrafo", "Texto de prueba")])
    nombre = validar_archivo_docx("bases_v1.docx", contenido)
    assert nombre == "bases_v1.docx"


def test_validar_par_archivos_presentes() -> None:
    """Si falta alguno de los dos nombres de archivo debe lanzar error."""
    with pytest.raises(ErrorValidacionArchivo, match="Debes seleccionar"):
        validar_par_archivos_presentes("", "nuevo.docx")

    with pytest.raises(ErrorValidacionArchivo, match="Debes seleccionar"):
        validar_par_archivos_presentes("original.docx", "   ")

    # No debe lanzar error cuando ambos están presentes
    validar_par_archivos_presentes("original.docx", "nuevo.docx")


def test_validar_documento_no_vacio() -> None:
    """Una lista vacía de bloques debe rechazarse como documento sin texto."""
    with pytest.raises(ErrorValidacionArchivo, match="no contiene texto para comparar"):
        validar_documento_no_vacio([], "vacio.docx")
