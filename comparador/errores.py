"""
Excepciones personalizadas de la aplicación "Comparar bases".

Definir errores propios nos permite distinguir entre fallos esperados
(por ejemplo, un archivo con formato incorrecto) y errores internos
inesperados, para mostrar siempre mensajes claros en español al usuario.
"""


class ErrorComparador(Exception):
    """Excepción base para todos los errores controlados de la aplicación."""


class ErrorValidacionArchivo(ErrorComparador):
    """
    Se lanza cuando un archivo subido no cumple las reglas de validación
    (falta archivo, extensión incorrecta, tamaño excedido, contraseña, vacío).
    """


class ErrorLecturaDocx(ErrorComparador):
    """
    Se lanza cuando python-docx no puede abrir o leer un archivo .docx,
    normalmente porque el archivo está corrupto o dañado.
    """
