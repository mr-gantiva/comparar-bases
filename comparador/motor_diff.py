"""
Motor de comparación de documentos (párrafo por párrafo y palabra por palabra).

Este módulo contiene únicamente funciones puras e independientes de Flask
para que sea fácil de entender, reutilizar y probar con pytest.
"""

from dataclasses import dataclass
from difflib import SequenceMatcher
import re

from comparador.lector_docx import BloqueTexto

# Expresión regular para dividir un párrafo en tres tipos de piezas (tokens):
#   \w+       -> palabras completas (letras, números y guión bajo, incluye tildes y ñ)
#   \s+       -> secuencias de espacios o saltos de línea
#   [^\w\s]   -> cualquier signo de puntuación, símbolo o emoji individual
PATRON_TOKENS = re.compile(r"\w+|\s+|[^\w\s]", re.UNICODE)

# Expresión regular para contar cuántas palabras reales (no espacios ni puntuación) cambiaron
PATRON_PALABRA = re.compile(r"\w+", re.UNICODE)

# Cuántos párrafos "hacia abajo" revisamos al buscar la pareja de un párrafo modificado.
# Sin este límite, se comparaba cada párrafo contra TODOS los demás (n × m comparaciones),
# y con secciones grandes muy editadas la comparación podía tardar minutos
# (en Render gratuito superaba el timeout de gunicorn → "Internal Server Error").
# Con la ventana, el trabajo crece de forma lineal: n × 25 comparaciones como máximo.
VENTANA_EMPAREJAMIENTO = 25


def _palabras_para_similitud(texto: str) -> list[str]:
    """
    Divide un texto en palabras y signos (sin espacios) para medir similitud.

    Comparar listas de palabras es mucho más rápido que comparar letra por letra,
    y para decidir "¿estos dos párrafos son el mismo, editado?" es igual de útil.
    """
    return [token for token in PATRON_TOKENS.findall(texto) if not token.isspace()]


@dataclass(frozen=True)
class FilaComparacion:
    """
    Representa una fila alineada en la pantalla dividida de resultados.

    Atributos:
        tipo: "igual", "eliminado", "agregado" o "modificado".
        num_original: número de bloque en el documento original (o None si fue agregado).
        num_nuevo: número de bloque en el documento a comparar (o None si fue eliminado).
        segmentos_original: lista de tuplas (texto, "igual" | "eliminado").
        segmentos_nuevo: lista de tuplas (texto, "igual" | "agregado").
    """

    tipo: str
    num_original: int | None
    num_nuevo: int | None
    segmentos_original: list[tuple[str, str]]
    segmentos_nuevo: list[tuple[str, str]]


@dataclass(frozen=True)
class ResumenComparacion:
    """Contadores globales y porcentaje de similitud entre ambos documentos."""

    parrafos_agregados: int
    parrafos_eliminados: int
    parrafos_modificados: int
    parrafos_iguales: int
    palabras_agregadas: int
    palabras_eliminadas: int
    similitud_porcentaje: float


@dataclass(frozen=True)
class ResultadoComparacion:
    """Resultado completo devuelto por el motor de diferencias."""

    filas: list[FilaComparacion]
    resumen: ResumenComparacion


def _normalizar_texto(
    texto: str,
    ignorar_mayusculas: bool,
    ignorar_espacios: bool,
) -> str:
    """
    Prepara un texto para compararlo según las opciones elegidas por el usuario.

    Parámetros:
        texto: texto original del bloque o token.
        ignorar_mayusculas: si es True, convierte todo a minúsculas.
        ignorar_espacios: si es True, colapsa múltiples espacios en uno y recorta bordes.

    Devuelve:
        str: texto normalizado solo para fines de comparación.
    """
    resultado = texto
    if ignorar_espacios:
        # Reemplazamos cualquier secuencia de espacios/saltos por un único espacio
        resultado = re.sub(r"\s+", " ", resultado).strip()
    if ignorar_mayusculas:
        resultado = resultado.lower()
    return resultado


def _unir_segmentos_consecutivos(segmentos: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """
    Agrupa segmentos seguidos que tengan el mismo estado ("igual", "eliminado", "agregado")
    para que el HTML final quede más limpio y legible.
    """
    if not segmentos:
        return []

    agrupados: list[tuple[str, str]] = [segmentos[0]]
    for texto, estado in segmentos[1:]:
        ultimo_texto, ultimo_estado = agrupados[-1]
        if estado == ultimo_estado:
            agrupados[-1] = (ultimo_texto + texto, ultimo_estado)
        else:
            agrupados.append((texto, estado))
    return agrupados


def _comparar_palabras(
    texto_original: str,
    texto_nuevo: str,
    ignorar_mayusculas: bool,
    ignorar_espacios: bool,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """
    Compara dos párrafos modificados a nivel de palabra/token usando SequenceMatcher.

    Devuelve:
        tupla con (segmentos_original, segmentos_nuevo).
    """
    base_orig = (
        re.sub(r"\s+", " ", texto_original).strip() if ignorar_espacios else texto_original
    )
    base_nuevo = (
        re.sub(r"\s+", " ", texto_nuevo).strip() if ignorar_espacios else texto_nuevo
    )

    tokens_orig = PATRON_TOKENS.findall(base_orig)
    tokens_nuevo = PATRON_TOKENS.findall(base_nuevo)

    # Si se ignoran mayúsculas, comparamos versiones en minúscula pero mostramos el texto real
    claves_orig = [t.lower() for t in tokens_orig] if ignorar_mayusculas else tokens_orig
    claves_nuevo = [t.lower() for t in tokens_nuevo] if ignorar_mayusculas else tokens_nuevo

    matcher = SequenceMatcher(None, claves_orig, claves_nuevo, autojunk=False)
    seg_orig: list[tuple[str, str]] = []
    seg_nuevo: list[tuple[str, str]] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        trozo_orig = "".join(tokens_orig[i1:i2])
        trozo_nuevo = "".join(tokens_nuevo[j1:j2])
        if tag == "equal":
            seg_orig.append((trozo_orig, "igual"))
            seg_nuevo.append((trozo_nuevo, "igual"))
        elif tag == "delete":
            seg_orig.append((trozo_orig, "eliminado"))
        elif tag == "insert":
            seg_nuevo.append((trozo_nuevo, "agregado"))
        elif tag == "replace":
            seg_orig.append((trozo_orig, "eliminado"))
            seg_nuevo.append((trozo_nuevo, "agregado"))

    return _unir_segmentos_consecutivos(seg_orig), _unir_segmentos_consecutivos(seg_nuevo)


def _crear_fila_modificada(
    bloque_orig: BloqueTexto,
    bloque_nuevo: BloqueTexto,
    ignorar_mayusculas: bool,
    ignorar_espacios: bool,
) -> FilaComparacion:
    """Construye una FilaComparacion de tipo 'modificado' comparando sus palabras."""
    seg_orig, seg_nuevo = _comparar_palabras(
        bloque_orig.texto,
        bloque_nuevo.texto,
        ignorar_mayusculas,
        ignorar_espacios,
    )
    return FilaComparacion(
        tipo="modificado",
        num_original=bloque_orig.numero,
        num_nuevo=bloque_nuevo.numero,
        segmentos_original=seg_orig,
        segmentos_nuevo=seg_nuevo,
    )


def _procesar_bloque_reemplazado(
    orig_slice: list[BloqueTexto],
    nuevo_slice: list[BloqueTexto],
    norm_orig_slice: list[str],
    norm_nuevo_slice: list[str],
    ignorar_mayusculas: bool,
    ignorar_espacios: bool,
) -> list[FilaComparacion]:
    """
    Procesa un bloque 'replace' devuelto por SequenceMatcher a nivel de párrafos.

    Si ambos lados tienen la misma cantidad de párrafos, los empareja uno a uno.
    Si tienen distinta cantidad, empareja por similitud (ratio >= 0.5) y deja
    los restantes como eliminados o agregados completos.
    """
    if len(orig_slice) == len(nuevo_slice):
        return [
            _crear_fila_modificada(b_orig, b_nuevo, ignorar_mayusculas, ignorar_espacios)
            for b_orig, b_nuevo in zip(orig_slice, nuevo_slice)
        ]

    filas: list[FilaComparacion] = []
    usados_nuevo: set[int] = set()
    emparejamientos: dict[int, int] = {}

    # Preparamos una sola vez las palabras de cada párrafo nuevo (evita repetir trabajo)
    palabras_nuevo = [_palabras_para_similitud(texto) for texto in norm_nuevo_slice]

    # Las parejas deben respetar el orden del documento: si el párrafo original 5
    # se emparejó con el nuevo 8, el original 6 solo puede emparejarse del 9 en adelante.
    inicio_busqueda = 0

    # Buscamos para cada párrafo original el párrafo nuevo más parecido (mínimo 50%)
    for idx_o, texto_o in enumerate(norm_orig_slice):
        mejor_idx = -1
        mejor_ratio = 0.5
        # Fijamos el párrafo original como seq2 para que difflib reutilice su índice interno
        matcher_par = SequenceMatcher(
            None, [], _palabras_para_similitud(texto_o), autojunk=False
        )
        fin_busqueda = min(len(norm_nuevo_slice), inicio_busqueda + VENTANA_EMPAREJAMIENTO)
        for idx_n in range(inicio_busqueda, fin_busqueda):
            matcher_par.set_seq1(palabras_nuevo[idx_n])
            # Descartamos rápido pares que matemáticamente no pueden superar mejor_ratio
            if matcher_par.real_quick_ratio() < mejor_ratio:
                continue
            if matcher_par.quick_ratio() < mejor_ratio:
                continue
            ratio = matcher_par.ratio()
            if ratio >= mejor_ratio:
                mejor_ratio = ratio
                mejor_idx = idx_n
        if mejor_idx != -1:
            emparejamientos[idx_o] = mejor_idx
            usados_nuevo.add(mejor_idx)
            inicio_busqueda = mejor_idx + 1

    siguiente_nuevo = 0
    for idx_o, b_orig in enumerate(orig_slice):
        if idx_o in emparejamientos:
            idx_n = emparejamientos[idx_o]
            # Emitimos antes los párrafos nuevos no emparejados que quedaron por encima
            while siguiente_nuevo < idx_n:
                if siguiente_nuevo not in usados_nuevo:
                    b_n = nuevo_slice[siguiente_nuevo]
                    filas.append(
                        FilaComparacion("agregado", None, b_n.numero, [], [(b_n.texto, "agregado")])
                    )
                siguiente_nuevo += 1
            filas.append(
                _crear_fila_modificada(
                    b_orig, nuevo_slice[idx_n], ignorar_mayusculas, ignorar_espacios
                )
            )
            if siguiente_nuevo == idx_n:
                siguiente_nuevo += 1
        else:
            filas.append(
                FilaComparacion("eliminado", b_orig.numero, None, [(b_orig.texto, "eliminado")], [])
            )

    while siguiente_nuevo < len(nuevo_slice):
        if siguiente_nuevo not in usados_nuevo:
            b_n = nuevo_slice[siguiente_nuevo]
            filas.append(
                FilaComparacion("agregado", None, b_n.numero, [], [(b_n.texto, "agregado")])
            )
        siguiente_nuevo += 1

    return filas


def _calcular_resumen(filas: list[FilaComparacion]) -> ResumenComparacion:
    """Calcula los contadores de párrafos, palabras y el porcentaje global de similitud."""
    p_agregados = sum(1 for f in filas if f.tipo == "agregado")
    p_eliminados = sum(1 for f in filas if f.tipo == "eliminado")
    p_modificados = sum(1 for f in filas if f.tipo == "modificado")
    p_iguales = sum(1 for f in filas if f.tipo == "igual")

    palabras_elim = 0
    palabras_agreg = 0
    chars_iguales = 0
    chars_totales = 0

    for fila in filas:
        for texto, estado in fila.segmentos_original:
            chars_totales += len(texto)
            if estado == "igual":
                chars_iguales += len(texto)
            elif estado == "eliminado":
                palabras_elim += len(PATRON_PALABRA.findall(texto))

        for texto, estado in fila.segmentos_nuevo:
            chars_totales += len(texto)
            if estado == "igual":
                chars_iguales += len(texto)
            elif estado == "agregado":
                palabras_agreg += len(PATRON_PALABRA.findall(texto))

    # Si no hubo diferencias en ninguna fila, garantizamos exactamente 100.0 %
    if p_agregados == 0 and p_eliminados == 0 and p_modificados == 0:
        similitud = 100.0
    elif chars_totales == 0:
        similitud = 100.0
    else:
        similitud = round((chars_iguales / chars_totales) * 100, 1)

    return ResumenComparacion(
        parrafos_agregados=p_agregados,
        parrafos_eliminados=p_eliminados,
        parrafos_modificados=p_modificados,
        parrafos_iguales=p_iguales,
        palabras_agregadas=palabras_agreg,
        palabras_eliminadas=palabras_elim,
        similitud_porcentaje=similitud,
    )


def comparar_documentos(
    bloques_original: list[BloqueTexto],
    bloques_nuevo: list[BloqueTexto],
    ignorar_mayusculas: bool = False,
    ignorar_espacios: bool = False,
) -> ResultadoComparacion:
    """
    Compara dos listas de bloques de texto en dos niveles (párrafos y palabras).

    Parámetros:
        bloques_original: bloques extraídos del documento original.
        bloques_nuevo: bloques extraídos del documento a comparar.
        ignorar_mayusculas: si es True, ignora diferencias entre mayúsculas y minúsculas.
        ignorar_espacios: si es True, ignora espacios extra e iniciales/finales.

    Devuelve:
        ResultadoComparacion: lista de filas alineadas y resumen estadístico.
    """
    norm_orig = [
        _normalizar_texto(b.texto, ignorar_mayusculas, ignorar_espacios)
        for b in bloques_original
    ]
    norm_nuevo = [
        _normalizar_texto(b.texto, ignorar_mayusculas, ignorar_espacios)
        for b in bloques_nuevo
    ]

    # autojunk=False evita que difflib ignore párrafos repetidos en documentos largos
    matcher = SequenceMatcher(None, norm_orig, norm_nuevo, autojunk=False)
    filas: list[FilaComparacion] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for b_orig, b_nuevo in zip(bloques_original[i1:i2], bloques_nuevo[j1:j2]):
                filas.append(
                    FilaComparacion(
                        tipo="igual",
                        num_original=b_orig.numero,
                        num_nuevo=b_nuevo.numero,
                        segmentos_original=[(b_orig.texto, "igual")],
                        segmentos_nuevo=[(b_nuevo.texto, "igual")],
                    )
                )
        elif tag == "delete":
            for b_orig in bloques_original[i1:i2]:
                filas.append(
                    FilaComparacion(
                        tipo="eliminado",
                        num_original=b_orig.numero,
                        num_nuevo=None,
                        segmentos_original=[(b_orig.texto, "eliminado")],
                        segmentos_nuevo=[],
                    )
                )
        elif tag == "insert":
            for b_nuevo in bloques_nuevo[j1:j2]:
                filas.append(
                    FilaComparacion(
                        tipo="agregado",
                        num_original=None,
                        num_nuevo=b_nuevo.numero,
                        segmentos_original=[],
                        segmentos_nuevo=[(b_nuevo.texto, "agregado")],
                    )
                )
        elif tag == "replace":
            filas.extend(
                _procesar_bloque_reemplazado(
                    bloques_original[i1:i2],
                    bloques_nuevo[j1:j2],
                    norm_orig[i1:i2],
                    norm_nuevo[j1:j2],
                    ignorar_mayusculas,
                    ignorar_espacios,
                )
            )

    resumen = _calcular_resumen(filas)
    return ResultadoComparacion(filas=filas, resumen=resumen)
