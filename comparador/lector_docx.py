"""
Lector de archivos Word (.docx) en memoria.

Extrae párrafos y tablas en el orden exacto en que aparecen en el documento,
conservando la numeración real e ignorando párrafos completamente vacíos.
"""

from dataclasses import dataclass
import io

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from comparador.errores import ErrorLecturaDocx


@dataclass(frozen=True)
class BloqueTexto:
    """
    Representa una unidad de texto extraída del documento Word.

    Atributos:
        numero (int): número correlativo real del bloque en el documento (desde 1).
        texto (str): contenido textual del párrafo o celda con su etiqueta.
        es_tabla (bool): True si el texto proviene de una celda de tabla.
    """

    numero: int
    texto: str
    es_tabla: bool = False


def _extraer_bloques_tabla(
    tabla: Table,
    num_tabla: int,
    contador_actual: int,
) -> tuple[list[BloqueTexto], int]:
    """
    Recorre todas las filas y celdas de una tabla y genera bloques etiquetados.

    Parámetros:
        tabla (Table): objeto tabla de python-docx.
        num_tabla (int): número secuencial de la tabla en el documento (1, 2, ...).
        contador_actual (int): último número de bloque asignado antes de la tabla.

    Devuelve:
        tuple[list[BloqueTexto], int]: lista de bloques no vacíos y el contador actualizado.
    """
    bloques: list[BloqueTexto] = []

    for idx_fila, fila in enumerate(tabla.rows, start=1):
        for idx_col, celda in enumerate(fila.cells, start=1):
            contador_actual += 1
            texto_limpio = celda.text.strip()
            if texto_limpio:
                etiqueta = f"[Tabla {num_tabla}, fila {idx_fila}, col {idx_col}]"
                bloques.append(
                    BloqueTexto(
                        numero=contador_actual,
                        texto=f"{etiqueta} {texto_limpio}",
                        es_tabla=True,
                    )
                )

    return bloques, contador_actual


def leer_docx(contenido: bytes, nombre_archivo: str = "documento.docx") -> list[BloqueTexto]:
    """
    Lee un archivo .docx desde bytes en memoria y extrae párrafos y tablas en orden.

    Parámetros:
        contenido (bytes): contenido binario completo del archivo .docx.
        nombre_archivo (str): nombre del archivo para mostrarlo si ocurre un error.

    Devuelve:
        list[BloqueTexto]: lista ordenada de bloques con texto no vacío.

    Lanza:
        ErrorLecturaDocx: si python-docx no puede abrir o interpretar el archivo.
    """
    try:
        # Abrimos desde BytesIO para no escribir archivos temporales en disco
        documento = Document(io.BytesIO(contenido))
    except Exception as exc:
        raise ErrorLecturaDocx(
            f"No se pudo leer {nombre_archivo}; puede estar dañado."
        ) from exc

    bloques: list[BloqueTexto] = []
    contador_bloques = 0
    contador_tablas = 0

    # qn("w:p") y qn("w:tbl") convierten la etiqueta corta al nombre XML completo de Word
    etiqueta_parrafo = qn("w:p")
    etiqueta_tabla = qn("w:tbl")

    # Iteramos directamente el cuerpo XML para respetar el orden real entre párrafos y tablas
    for elemento in documento.element.body:
        if elemento.tag == etiqueta_parrafo:
            contador_bloques += 1
            parrafo = Paragraph(elemento, documento)
            if parrafo.text.strip():
                bloques.append(
                    BloqueTexto(numero=contador_bloques, texto=parrafo.text, es_tabla=False)
                )
        elif elemento.tag == etiqueta_tabla:
            contador_tablas += 1
            tabla = Table(elemento, documento)
            bloques_tabla, contador_bloques = _extraer_bloques_tabla(
                tabla, contador_tablas, contador_bloques
            )
            bloques.extend(bloques_tabla)

    return bloques
