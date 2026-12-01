---
title: Comparar bases
emoji: 📄
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
---

# Comparar bases

Aplicación local para comparar dos documentos Word (`.docx`) lado a lado sin subir archivos a internet.

- **Izquierda (Original):** muestra en **rojo tachado** el texto eliminado.
- **Derecha (A comparar):** muestra en **verde subrayado** el texto agregado.
- **Privacidad:** todo se procesa en memoria dentro de tu computador; los documentos nunca salen de tu equipo ni se guardan en disco.

---

## Requisitos previos (solo la primera vez)

1. Tener **Windows** con **Python 3.11 o superior** instalado.
   - Si no lo tienes, descárgalo desde [python.org/downloads](https://www.python.org/downloads/).
   - Durante la instalación, marca la casilla **"Add Python to PATH"**.

---

## Instalación (solo una vez)

1. Abre la carpeta del proyecto (`d:\comparar-bases`).
2. Haz doble clic en **`instalar.bat`**.
3. Espera a que cree el entorno virtual (`venv`) e instale las librerías necesarias.
4. Cuando veas **"Instalación completada con éxito"**, cierra la ventana.

---

## Cómo usar la aplicación

1. Haz doble clic en **`iniciar.bat`**.
2. Se abrirá una ventana negra (el servidor local) y automáticamente se abrirá tu navegador en `http://127.0.0.1:5000`.
3. Arrastra o haz clic para elegir:
   - **Documento original** (`.docx`)
   - **Documento a comparar** (`.docx`)
4. Opcionalmente marca:
   - **Ignorar mayúsculas/minúsculas**
   - **Ignorar espacios extra**
5. Haz clic en **Comparar**.
6. En la pantalla de resultado puedes:
   - Desplazarte con **scroll sincronizado** entre ambas columnas.
   - Saltar entre diferencias con **◀ Cambio anterior** y **Cambio siguiente ▶**.
   - Marcar **Mostrar solo cambios** para ocultar los párrafos iguales.
   - Hacer clic en **Descargar informe HTML** para guardar un archivo `.html` que puedes abrir o imprimir sin necesidad de tener la app abierta.
7. Cuando termines, cierra la ventana negra de `iniciar.bat`.

---

## Alcance de esta versión (v1)

Esta versión compara el **texto** de párrafos y tablas en el orden real del documento (las celdas de tabla aparecen etiquetadas como `[Tabla N, fila F, col C]`).

**No se compara en v1:**
- Imágenes o gráficos.
- Formato visual (negritas, cursivas, colores o tamaños de letra).
- Encabezados, pies de página, notas al pie o comentarios.
- Archivos `.doc` antiguos (Word 97-2003): ábrelos en Word y guárdalos como `.docx`.
- Documentos protegidos con contraseña.

---

## Cómo ejecutar las pruebas automáticas (`pytest`)

Si quieres comprobar que toda la lógica funciona correctamente, abre **Git Bash** en la carpeta del proyecto y ejecuta:

```bash
cd /d/comparar-bases
source venv/Scripts/activate
pytest
```

---

## Problemas comunes

- **El navegador muestra una página antigua o no carga:** cierra todas las ventanas negras de `iniciar.bat` y vuelve a abrirlo. Presiona `Ctrl + F5` en el navegador.
- **Mensaje "El formato .doc no es compatible":** abre el archivo en Microsoft Word y usa *Archivo → Guardar como → Documento de Word (.docx)*.
- **Ocurrió un error inesperado:** revisa el archivo `registro.log` en la carpeta del proyecto para ver el detalle técnico.
