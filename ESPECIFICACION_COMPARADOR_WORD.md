# Especificación: Comparador de documentos Word ("Comparar bases")

> **Para Antigravity:** este documento es la especificación completa del proyecto.
> Léelo entero antes de escribir código. Trabaja **por fases** (sección 9) y detente al final
> de cada fase para que el usuario revise. El usuario es un **programador de nivel básico**:
> el código debe ser simple, legible y **muy comentado en español**.

---

## 1. Objetivo

Aplicación local (corre en el propio computador, sin internet) que:

1. Pide **dos archivos Word (.docx)**: el **documento original** y el **documento a comparar**.
2. Analiza las diferencias entre ambos.
3. Muestra el resultado en **pantalla dividida**:
   - **Izquierda:** documento original, con el **texto eliminado** marcado en **rojo tachado**.
   - **Derecha:** documento a comparar, con el **texto agregado** marcado en **verde subrayado**.
   - Los párrafos modificados aparecen **alineados a la misma altura** en ambos lados.

Los documentos **nunca salen del computador** (privacidad: pueden ser bases de licitación, contratos, etc.).

---

## 2. Decisión técnica (stack)

| Pieza | Elección | Por qué |
|---|---|---|
| Lenguaje | **Python 3.11+** | Legible para un programador básico. |
| Servidor web local | **Flask** | Mínimo y fácil de entender. Corre en `http://127.0.0.1:5000`. |
| Lectura de Word | **python-docx** | Lee párrafos y tablas de archivos .docx. |
| Comparación | **difflib** (librería estándar de Python) | Sin dependencias extra; suficiente para texto. |
| Interfaz | **HTML + CSS + JavaScript simple** (plantillas Jinja2 de Flask) | Sin frameworks (nada de React/Vue). |
| Pruebas | **pytest** | Pruebas automáticas de la lógica. |

**No usar:** bases de datos, React, Node, Docker, servicios en la nube, ni APIs externas.

**Arranque para el usuario (Windows):** doble clic en `iniciar.bat`, que activa el entorno virtual,
levanta el servidor y abre el navegador automáticamente.

---

## 3. Estructura de carpetas esperada

```
comparar-bases/
├── app.py                  # Punto de entrada Flask: rutas y manejo de errores
├── comparador/
│   ├── __init__.py
│   ├── lector_docx.py      # Extrae el texto del .docx (párrafos + tablas, en orden)
│   ├── validaciones.py     # Valida los archivos subidos (tipo, tamaño, integridad)
│   ├── motor_diff.py       # Algoritmo de comparación (párrafos y palabras)
│   └── errores.py          # Excepciones propias con mensajes claros en español
├── templates/
│   ├── base.html
│   ├── inicio.html         # Formulario: subir original + documento a comparar
│   └── resultado.html      # Pantalla dividida con las diferencias
├── static/
│   ├── estilos.css
│   └── resultado.js        # Scroll sincronizado y navegación entre cambios
├── tests/
│   ├── conftest.py         # Genera .docx de prueba con python-docx (no subirlos a mano)
│   ├── test_lector_docx.py
│   ├── test_validaciones.py
│   ├── test_motor_diff.py
│   └── test_app.py         # Pruebas de las rutas Flask con el cliente de pruebas
├── requirements.txt        # Versiones fijadas (flask, python-docx, pytest)
├── iniciar.bat             # Arranque con doble clic en Windows
├── instalar.bat            # Crea venv e instala dependencias (solo la primera vez)
└── README.md               # Guía en español, paso a paso, para un principiante
```

---

## 4. Requisitos funcionales

### 4.1 Pantalla de inicio (`/`)
- Dos zonas de carga claramente rotuladas: **"Documento original"** y **"Documento a comparar"**.
- Cada zona acepta **clic para elegir** y **arrastrar y soltar**.
- Al elegir un archivo se muestra su **nombre y tamaño**.
- Botón **"Comparar"** deshabilitado hasta que ambos archivos estén cargados.
- Opciones (casillas, desmarcadas por defecto):
  - "Ignorar mayúsculas/minúsculas"
  - "Ignorar espacios extra" (varios espacios = uno; ignora espacios al inicio/fin)
- Mientras se procesa: indicador "Analizando documentos…" y botón bloqueado (evita doble envío).

### 4.2 Extracción de texto (`lector_docx.py`)
- Recorrer el cuerpo del documento **en el orden real** (párrafos y tablas intercalados),
  no "todos los párrafos y luego todas las tablas". Pista: iterar `document.element.body`
  y distinguir elementos `w:p` y `w:tbl`.
- Cada **celda de tabla** se trata como un bloque de texto, con una etiqueta tipo
  `[Tabla 1, fila 2, col 3]` para que el usuario sepa de dónde viene.
- Conservar el **número de párrafo** de cada bloque (para mostrarlo en el resultado).
- Ignorar párrafos completamente vacíos (pero sin perder la numeración real).
- Fuera de alcance v1: imágenes, formato (negrita, colores), encabezados/pies de página,
  notas al pie, comentarios. Documentarlo en el README.

### 4.3 Motor de comparación (`motor_diff.py`)
Comparación en **dos niveles**:

1. **Nivel párrafo:** `difflib.SequenceMatcher` sobre la lista de párrafos de ambos documentos.
   Produce operaciones: `igual`, `eliminado`, `agregado`, `modificado`.
2. **Nivel palabra (solo en párrafos `modificado`):** dividir en tokens (palabras, espacios y
   signos de puntuación por separado, con una expresión regular) y volver a usar
   `SequenceMatcher` para marcar exactamente qué palabras se eliminaron o agregaron.
   - Usar `autojunk=False` para no perder precisión en textos largos.
   - Si un bloque "reemplazado" contiene distinto número de párrafos en cada lado, emparejarlos
     por similitud (`ratio()` ≥ 0.5); los que no tengan pareja se marcan como eliminado/agregado completo.

**Salida del motor:** una lista de "filas" (estructura de datos simple, p. ej. `dataclass`),
cada una con:
```
tipo: "igual" | "eliminado" | "agregado" | "modificado"
num_original: int | None
num_nuevo: int | None
segmentos_original: lista de (texto, "igual" | "eliminado")
segmentos_nuevo:    lista de (texto, "igual" | "agregado")
```
Más un **resumen**: cantidad de párrafos agregados, eliminados, modificados y palabras
agregadas/eliminadas, y un **porcentaje de similitud** global.

El motor debe ser **independiente de Flask** (funciones puras), para poder probarlo solo.

### 4.4 Pantalla de resultado (`/comparar`, método POST)
- Cabecera con nombres de ambos archivos y el **resumen** (contadores + % de similitud).
- **Dos columnas** de igual ancho, cada una con su propio scroll, **scroll sincronizado**
  (al desplazar una, se mueve la otra).
- Cada fila del motor se pinta como una fila de dos celdas alineadas (misma altura en ambos lados).
- Estilos:
  - Eliminado (izquierda): fondo rojo claro + `text-decoration: line-through`.
  - Agregado (derecha): fondo verde claro + subrayado.
  - Párrafo completo eliminado: celda derecha vacía con fondo gris rayado (y viceversa).
  - Párrafo igual: texto normal.
- Botones **"◀ Cambio anterior"** / **"Cambio siguiente ▶"** que saltan entre filas con diferencias.
- Casilla **"Mostrar solo cambios"** que oculta las filas iguales.
- **Leyenda** de colores visible.
- Botón **"Nueva comparación"** (vuelve al inicio) y **"Descargar informe HTML"**
  (un único .html autocontenido con el resultado, para compartir o imprimir).
- Si los documentos son idénticos: mensaje claro "Los documentos son idénticos" en vez de la tabla.
- Los colores no deben ser la única pista: añadir también el tachado/subrayado (accesibilidad).

---

## 5. Validación y manejo de errores (obligatorio)

Cada error debe mostrar al usuario un **mensaje claro en español** en la pantalla de inicio
(nunca una página de error de Python/Flask). Definir excepciones propias en `errores.py`.

| Caso | Cómo detectarlo | Mensaje al usuario |
|---|---|---|
| Falta uno de los archivos | campo vacío en el formulario | "Debes seleccionar el documento original y el documento a comparar." |
| Extensión distinta de .docx | revisar extensión (sin distinguir mayúsculas) | "Solo se aceptan archivos Word .docx." |
| Archivo .doc antiguo | extensión `.doc` | "El formato .doc (Word 97-2003) no es compatible. Ábrelo en Word y usa 'Guardar como' → .docx." |
| Archivo renombrado (no es realmente .docx) | los primeros bytes deben ser `PK\x03\x04` (zip) | "El archivo X no es un Word válido o está dañado." |
| Word protegido con contraseña | empieza con `D0 CF 11 E0` (contenedor OLE cifrado) | "El archivo X está protegido con contraseña. Quita la protección e inténtalo de nuevo." |
| Archivo corrupto | `python-docx` lanza excepción al abrirlo | "No se pudo leer X; puede estar dañado." |
| Archivo demasiado grande | límite de **20 MB** (`MAX_CONTENT_LENGTH` en Flask + manejador 413) | "El archivo supera el máximo de 20 MB." |
| Documento sin texto | lista de párrafos vacía | "El documento X no contiene texto para comparar." |
| Error inesperado | `try/except` general en la ruta, registrar en log | "Ocurrió un error inesperado. Revisa el archivo `registro.log`." |

Además:
- **Seguridad:** escapar SIEMPRE el texto de los documentos al pintarlo en HTML (Jinja2 lo hace
  por defecto; **prohibido** usar `|safe` con texto del usuario). Usar `secure_filename`.
- **Archivos en memoria:** procesar los archivos con `io.BytesIO`, sin guardarlos en disco.
- **Servidor solo local:** `host="127.0.0.1"`, `debug=False` en `iniciar.bat`.
- **Registro:** usar el módulo `logging` hacia `registro.log` (sin guardar el contenido de los documentos).

---

## 6. Requisitos de calidad del código

- **Comentarios en español** explicando el *por qué*, no solo el *qué*. Cada función con
  docstring: qué hace, parámetros, qué devuelve y qué errores puede lanzar.
- Funciones cortas (idealmente < 40 líneas), nombres descriptivos en español.
- Type hints en todas las funciones.
- Nada de "código mágico": si se usa una expresión regular, explicarla en un comentario.
- `requirements.txt` con versiones fijadas.

---

## 7. Pruebas automáticas (pytest)

Los `.docx` de prueba se **generan en `conftest.py`** con python-docx (fixtures), no se suben a mano.
Casos mínimos:

**Lector**
- Lee párrafos en orden.
- Lee tablas intercaladas en su posición correcta.
- Ignora párrafos vacíos sin romper la numeración.

**Validaciones**
- Rechaza `.txt`, `.pdf` y `.doc`.
- Rechaza un archivo `.docx` que en realidad es texto renombrado.
- Rechaza un archivo con cabecera OLE (simula protegido con contraseña).
- Acepta un .docx válido.

**Motor de diferencias**
- Documentos idénticos → 0 cambios, 100 % similitud.
- Palabra agregada al medio de una frase → solo esa palabra marcada como agregada.
- Palabra eliminada → solo esa palabra marcada como eliminada.
- Párrafo completo agregado / eliminado.
- Párrafo movido de lugar → aparece como eliminado en un sitio y agregado en otro (comportamiento esperado v1).
- Opciones "ignorar mayúsculas" e "ignorar espacios" funcionan.
- Textos con tildes, ñ y emojis no se rompen.
- Documento de 2.000 párrafos se compara en menos de 5 segundos.

**App (rutas Flask)**
- `GET /` responde 200.
- `POST /comparar` sin archivos → mensaje de error, no excepción.
- `POST /comparar` con dos .docx válidos → 200 y contiene las marcas de agregado/eliminado.
- Texto con `<script>` dentro del documento aparece escapado.

**Criterio:** `pytest` debe terminar en verde al cierre de cada fase.

---

## 8. Criterios de aceptación (prueba manual del usuario)

1. Ejecuto `instalar.bat` una vez y `iniciar.bat` abre el navegador en la app.
2. Subo dos versiones de unas bases: veo a la izquierda lo eliminado en rojo tachado y a la
   derecha lo agregado en verde subrayado, con los párrafos alineados.
3. Los botones de "cambio siguiente/anterior" me llevan por cada diferencia.
4. Si subo un PDF, un .doc o un archivo dañado, veo un mensaje claro y la app no se cae.
5. Puedo descargar el informe HTML y abrirlo sin la app.

---

## 9. Plan por fases (detenerse al final de cada una)

| Fase | Entregable | Verificación |
|---|---|---|
| **1. Base** | Estructura de carpetas, `requirements.txt`, `instalar.bat`, `iniciar.bat`, Flask con página de inicio vacía | La app abre en el navegador |
| **2. Lectura y validación** | `lector_docx.py`, `validaciones.py`, `errores.py` + sus pruebas | `pytest` verde |
| **3. Motor de diferencias** | `motor_diff.py` + pruebas (nivel párrafo y palabra) | `pytest` verde |
| **4. Interfaz** | Formulario de carga, pantalla dividida, estilos, scroll sincronizado, navegación | Prueba manual con dos .docx de ejemplo |
| **5. Extras y cierre** | "Solo cambios", opciones de ignorar, informe HTML descargable, README para principiantes | Criterios de aceptación de la sección 8 |

Al cerrar cada fase, entregar: lista de archivos creados/modificados, cómo probarlo, y
resultado de `pytest`.

---

## 10. Mejoras futuras (NO implementar en v1)

- Comparar también formato (negritas, cursivas), encabezados, pies y notas al pie.
- Detectar párrafos **movidos** y marcarlos en otro color.
- Exportar el resultado a Word con control de cambios o a PDF.
- Empaquetar como programa de escritorio (.exe) con PyInstaller.
- Soporte para PDF.
