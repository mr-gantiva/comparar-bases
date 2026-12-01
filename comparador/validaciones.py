"""
Validaciones de los archivos Word (.docx) subidos por el usuario.

Todas las comprobaciones se hacen en memoria (sobre los bytes del archivo)
para no guardar documentos confidenciales en el disco del computador.
"""

from pathlib import Path
from werkzeug.utils import secure_filename

from comparador.errores import ErrorValidacionArchivo

# Límite máximo permitido por archivo: 20 MB en bytes
TAMANO_MAXIMO_BYTES: int = 20 * 1024 * 1024

# Los archivos .docx reales son archivos ZIP y siempre comienzan con estos 4 bytes
CABECERA_ZIP: bytes = b"PK\x03\x04"

# Los archivos Word protegidos con contraseña usan un contenedor OLE cifrado
# que comienza con esta firma hexadecimal (D0 CF 11 E0)
CABECERA_OLE: bytes = b"\xD0\xCF\x11\xE0"


def _limpiar_nombre(nombre_archivo: str) -> str:
    """
    Limpia el nombre del archivo para evitar caracteres peligrosos en mensajes o rutas.

    Parámetros:
        nombre_archivo (str): nombre original recibido desde el navegador.

    Devuelve:
        str: nombre seguro para mostrar al usuario.
    """
    nombre_seguro = secure_filename(nombre_archivo)
    return nombre_seguro or "documento.docx"


def validar_par_archivos_presentes(nombre_original: str, nombre_comparar: str) -> None:
    """
    Verifica que el usuario haya seleccionado ambos archivos en el formulario.

    Parámetros:
        nombre_original (str): nombre del archivo original.
        nombre_comparar (str): nombre del archivo a comparar.

    Lanza:
        ErrorValidacionArchivo: si falta cualquiera de los dos archivos.
    """
    if not nombre_original.strip() or not nombre_comparar.strip():
        raise ErrorValidacionArchivo(
            "Debes seleccionar el documento original y el documento a comparar."
        )


def validar_archivo_docx(
    nombre_archivo: str,
    contenido: bytes,
    tamano_maximo: int = TAMANO_MAXIMO_BYTES,
) -> str:
    """
    Valida extensión, tamaño y firma binaria real de un archivo .docx en memoria.

    Parámetros:
        nombre_archivo (str): nombre del archivo subido.
        contenido (bytes): bytes completos del archivo.
        tamano_maximo (int): tamaño máximo permitido en bytes (por defecto 20 MB).

    Devuelve:
        str: nombre seguro del archivo validado.

    Lanza:
        ErrorValidacionArchivo: si el archivo no es un .docx válido o supera el límite.
    """
    nombre_seguro = _limpiar_nombre(nombre_archivo)
    extension = Path(nombre_archivo).suffix.lower()

    if extension == ".doc":
        raise ErrorValidacionArchivo(
            "El formato .doc (Word 97-2003) no es compatible. "
            "Ábrelo en Word y usa 'Guardar como' → .docx."
        )

    if extension != ".docx":
        raise ErrorValidacionArchivo("Solo se aceptan archivos Word .docx.")

    if len(contenido) > tamano_maximo:
        raise ErrorValidacionArchivo("El archivo supera el máximo de 20 MB.")

    # Revisamos primero la firma OLE porque un .docx cifrado tampoco empieza con PK\x03\x04
    if contenido.startswith(CABECERA_OLE):
        raise ErrorValidacionArchivo(
            f"El archivo {nombre_seguro} está protegido con contraseña. "
            "Quita la protección e inténtalo de nuevo."
        )

    if not contenido.startswith(CABECERA_ZIP):
        raise ErrorValidacionArchivo(
            f"El archivo {nombre_seguro} no es un Word válido o está dañado."
        )

    return nombre_seguro


def validar_documento_no_vacio(bloques: list, nombre_archivo: str) -> None:
    """
    Verifica que el documento contenga al menos un bloque de texto para comparar.

    Parámetros:
        bloques (list): lista de bloques extraídos por el lector.
        nombre_archivo (str): nombre del archivo para incluirlo en el mensaje.

    Lanza:
        ErrorValidacionArchivo: si la lista de bloques está vacía.
    """
    if not bloques:
        raise ErrorValidacionArchivo(
            f"El documento {nombre_archivo} no contiene texto para comparar."
        )
