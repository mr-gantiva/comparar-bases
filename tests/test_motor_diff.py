"""
Pruebas automáticas para el motor de comparación (`comparador/motor_diff.py`).
"""

import time

from comparador.lector_docx import BloqueTexto
from comparador.motor_diff import comparar_documentos


def _bloques(textos: list[str]) -> list[BloqueTexto]:
    """Función auxiliar para crear bloques numerados rápidamente en los tests."""
    return [BloqueTexto(numero=i, texto=t) for i, t in enumerate(textos, start=1)]


def test_documentos_identicos() -> None:
    """Documentos iguales deben dar 0 cambios y 100 % de similitud."""
    doc = _bloques(["Artículo 1: Objeto del contrato.", "Artículo 2: Plazo."])
    resultado = comparar_documentos(doc, doc)

    assert all(f.tipo == "igual" for f in resultado.filas)
    assert resultado.resumen.parrafos_agregados == 0
    assert resultado.resumen.parrafos_eliminados == 0
    assert resultado.resumen.parrafos_modificados == 0
    assert resultado.resumen.palabras_agregadas == 0
    assert resultado.resumen.palabras_eliminadas == 0
    assert resultado.resumen.similitud_porcentaje == 100.0


def test_palabra_agregada_al_medio() -> None:
    """Solo la palabra nueva debe marcarse como 'agregado'."""
    orig = _bloques(["El plazo será de diez días."])
    nuevo = _bloques(["El plazo será de diez días hábiles."])

    resultado = comparar_documentos(orig, nuevo)

    assert len(resultado.filas) == 1
    fila = resultado.filas[0]
    assert fila.tipo == "modificado"
    assert (" hábiles", "agregado") in fila.segmentos_nuevo
    assert resultado.resumen.palabras_agregadas == 1
    assert resultado.resumen.palabras_eliminadas == 0


def test_palabra_eliminada() -> None:
    """Solo la palabra quitada debe marcarse como 'eliminado'."""
    orig = _bloques(["Pago total al contado inmediato."])
    nuevo = _bloques(["Pago total al contado."])

    resultado = comparar_documentos(orig, nuevo)

    assert len(resultado.filas) == 1
    fila = resultado.filas[0]
    assert fila.tipo == "modificado"
    assert (" inmediato", "eliminado") in fila.segmentos_original
    assert resultado.resumen.palabras_eliminadas == 1
    assert resultado.resumen.palabras_agregadas == 0


def test_parrafo_completo_agregado_y_eliminado() -> None:
    """Un párrafo nuevo aparece como 'agregado' y uno quitado como 'eliminado'."""
    orig = _bloques(["Párrafo A", "Párrafo B"])
    nuevo = _bloques(["Párrafo A", "Párrafo C"])

    # Con un párrafo intermedio igual, B se elimina y C se agrega si están en posiciones distintas
    orig2 = _bloques(["Inicio", "Párrafo eliminado", "Fin"])
    nuevo2 = _bloques(["Inicio", "Fin", "Párrafo agregado"])
    resultado = comparar_documentos(orig2, nuevo2)

    tipos = [f.tipo for f in resultado.filas]
    assert tipos == ["igual", "eliminado", "igual", "agregado"]
    assert resultado.resumen.parrafos_eliminados == 1
    assert resultado.resumen.parrafos_agregados == 1


def test_parrafo_movido_de_lugar() -> None:
    """Comportamiento v1: un párrafo movido aparece eliminado en su origen y agregado en su destino."""
    orig = _bloques(["Primero", "Movido", "Último"])
    nuevo = _bloques(["Primero", "Último", "Movido"])

    resultado = comparar_documentos(orig, nuevo)
    tipos = [f.tipo for f in resultado.filas]

    assert "eliminado" in tipos
    assert "agregado" in tipos


def test_opciones_ignorar_mayusculas_y_espacios() -> None:
    """Las opciones de ignorar mayúsculas y espacios extra deben evitar falsos cambios."""
    orig = _bloques(["Cláusula   Primera:   Vigencia"])
    nuevo = _bloques(["cláusula primera: vigencia"])

    con_diferencias = comparar_documentos(orig, nuevo)
    assert con_diferencias.resumen.parrafos_modificados == 1

    sin_diferencias = comparar_documentos(
        orig,
        nuevo,
        ignorar_mayusculas=True,
        ignorar_espacios=True,
    )
    assert sin_diferencias.resumen.parrafos_modificados == 0
    assert sin_diferencias.resumen.similitud_porcentaje == 100.0


def test_tildes_enie_y_emojis() -> None:
    """Caracteres Unicode del español y emojis deben compararse correctamente."""
    orig = _bloques(["Sección ñoña 📄 aprobada"])
    nuevo = _bloques(["Sección ñoña ✅ aprobada"])

    resultado = comparar_documentos(orig, nuevo)
    assert resultado.filas[0].tipo == "modificado"
    assert ("📄", "eliminado") in resultado.filas[0].segmentos_original
    assert ("✅", "agregado") in resultado.filas[0].segmentos_nuevo


def test_rendimiento_dos_mil_parrafos() -> None:
    """Un documento de 2.000 párrafos debe compararse en menos de 5 segundos."""
    orig = _bloques([f"Cláusula número {i} del contrato vigente." for i in range(2000)])
    nuevo = _bloques(
        [
            f"Cláusula número {i} del contrato actualizado."
            if i % 100 == 0
            else f"Cláusula número {i} del contrato vigente."
            for i in range(2000)
        ]
    )

    inicio = time.perf_counter()
    resultado = comparar_documentos(orig, nuevo)
    duracion = time.perf_counter() - inicio

    assert duracion < 5.0
    assert resultado.resumen.parrafos_modificados == 20


def test_rendimiento_seccion_muy_editada_con_distinta_cantidad() -> None:
    """
    Prueba de regresión del error "Internal Server Error" en Render.

    Caso difícil: una sección grande muy reescrita, donde además cada versión
    tiene distinta cantidad de párrafos. Antes se comparaba cada párrafo contra
    todos los demás (400 párrafos ≈ 26 s en un PC; en Render superaba el timeout).
    Con la ventana de emparejamiento debe tardar muy poco.
    """
    import random

    generador = random.Random(1)  # semilla fija: la prueba siempre usa los mismos textos
    vocabulario = (
        "el la de que en los las por para con una oferente plazo garantía "
        "contrato bases licitación monto"
    ).split()

    def frase() -> str:
        return " ".join(generador.choice(vocabulario) for _ in range(generador.randint(3, 40)))

    original = _bloques([frase() for _ in range(400)])
    nuevo = _bloques([frase() for _ in range(390)])

    inicio = time.perf_counter()
    resultado = comparar_documentos(original, nuevo)
    duracion = time.perf_counter() - inicio

    # Margen amplio para computadores lentos; antes del arreglo tardaba ~26 s.
    assert duracion < 5.0
    # Todos los párrafos deben aparecer en el resultado (ninguno se pierde)
    nums_original = {f.num_original for f in resultado.filas if f.num_original is not None}
    nums_nuevo = {f.num_nuevo for f in resultado.filas if f.num_nuevo is not None}
    assert len(nums_original) == 400
    assert len(nums_nuevo) == 390
