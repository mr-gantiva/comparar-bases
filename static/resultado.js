/**
 * Lógica interactiva de la pantalla de resultado:
 * 1. Iguala la altura de cada par de filas entre izquierda y derecha.
 * 2. Sincroniza el scroll vertical de ambas columnas.
 * 3. Permite saltar entre diferencias con "Cambio anterior" / "Cambio siguiente".
 * 4. Filtra filas iguales con "Mostrar solo cambios".
 * 5. Genera y descarga un informe HTML autocontenido.
 */
(function () {
    const panelOriginal = document.getElementById("panel-original");
    const panelNuevo = document.getElementById("panel-nuevo");
    const btnAnterior = document.getElementById("btn-anterior");
    const btnSiguiente = document.getElementById("btn-siguiente");
    const contadorCambios = document.getElementById("contador-cambios");
    const chkSoloCambios = document.getElementById("chk-solo-cambios");
    const btnDescargar = document.getElementById("btn-descargar-informe");
    const pantallaCargaResultado = document.getElementById("pantalla-carga-resultado");
    const contenedorComparacion = document.getElementById("contenedor-comparacion");

    if (!panelOriginal || !panelNuevo) {
        return;
    }

    const celdasIzq = Array.from(panelOriginal.querySelectorAll(".celda-fila"));
    const celdasDer = Array.from(panelNuevo.querySelectorAll(".celda-fila"));

    /**
     * Iguala la altura de cada fila visible en ambas columnas para que los párrafos
     * aparezcan siempre alineados a la misma altura.
     */
    function sincronizarAlturas() {
        for (let i = 0; i < celdasIzq.length; i++) {
            if (celdasIzq[i].classList.contains("oculto")) {
                continue;
            }
            celdasIzq[i].style.minHeight = "auto";
            celdasDer[i].style.minHeight = "auto";

            const alturaMaxima = Math.max(
                celdasIzq[i].offsetHeight,
                celdasDer[i].offsetHeight
            );
            celdasIzq[i].style.minHeight = alturaMaxima + "px";
            celdasDer[i].style.minHeight = alturaMaxima + "px";
        }
    }

    // Evita bucles infinitos cuando un panel actualiza el scroll del otro
    let sincronizando = false;

    function vincularScroll(origen, destino) {
        origen.addEventListener("scroll", function () {
            if (sincronizando) {
                return;
            }
            sincronizando = true;
            destino.scrollTop = origen.scrollTop;
            window.requestAnimationFrame(function () {
                sincronizando = false;
            });
        });
    }

    vincularScroll(panelOriginal, panelNuevo);
    vincularScroll(panelNuevo, panelOriginal);

    // Recopilamos los índices de las filas que tienen algún cambio
    const indicesCambios = [];
    for (let i = 0; i < celdasIzq.length; i++) {
        if (celdasIzq[i].classList.contains("es-cambio")) {
            indicesCambios.push(i);
        }
    }

    let posicionActual = -1;

    function actualizarContador() {
        if (indicesCambios.length === 0) {
            contadorCambios.textContent = "0 cambios";
            btnAnterior.disabled = true;
            btnSiguiente.disabled = true;
            return;
        }
        if (posicionActual === -1) {
            contadorCambios.textContent = indicesCambios.length + " cambios";
        } else {
            contadorCambios.textContent =
                "Cambio " + (posicionActual + 1) + " de " + indicesCambios.length;
        }
    }

    function irACambio(nuevaPosicion) {
        if (indicesCambios.length === 0) {
            return;
        }

        if (posicionActual !== -1) {
            const idxPrevio = indicesCambios[posicionActual];
            celdasIzq[idxPrevio].classList.remove("fila-activa");
            celdasDer[idxPrevio].classList.remove("fila-activa");
        }

        posicionActual = nuevaPosicion;
        const idxFila = indicesCambios[posicionActual];
        const celdaObjetivo = celdasIzq[idxFila];

        celdaObjetivo.classList.add("fila-activa");
        celdasDer[idxFila].classList.add("fila-activa");

        const destinoScroll = Math.max(0, celdaObjetivo.offsetTop - 40);
        panelOriginal.scrollTo({ top: destinoScroll, behavior: "smooth" });
        panelNuevo.scrollTo({ top: destinoScroll, behavior: "smooth" });

        actualizarContador();
    }

    btnSiguiente.addEventListener("click", function () {
        if (indicesCambios.length === 0) return;
        const siguiente = (posicionActual + 1) % indicesCambios.length;
        irACambio(siguiente);
    });

    btnAnterior.addEventListener("click", function () {
        if (indicesCambios.length === 0) return;
        const anterior =
            posicionActual <= 0 ? indicesCambios.length - 1 : posicionActual - 1;
        irACambio(anterior);
    });

    // Filtra las filas sin diferencias cuando el usuario marca "Mostrar solo cambios"
    if (chkSoloCambios) {
        chkSoloCambios.addEventListener("change", function () {
            const ocultarIguales = chkSoloCambios.checked;
            for (let i = 0; i < celdasIzq.length; i++) {
                if (!celdasIzq[i].classList.contains("es-cambio")) {
                    celdasIzq[i].classList.toggle("oculto", ocultarIguales);
                    celdasDer[i].classList.toggle("oculto", ocultarIguales);
                }
            }
            sincronizarAlturas();
        });
    }

    /**
     * Genera un único archivo HTML autocontenido (sin dependencias externas)
     * para poder abrirlo, compartirlo o imprimirlo sin tener la aplicación abierta.
     */
    function descargarInformeHtml() {
        const cabeceraInfo = document.querySelector(".cabecera-resultado");
        const nombresTexto = cabeceraInfo
            ? cabeceraInfo.querySelector(".nombres-archivos").innerHTML
            : "";
        const resumenHtml = cabeceraInfo
            ? cabeceraInfo.querySelector(".resumen-grid").innerHTML
            : "";

        let filasTabla = "";
        for (let i = 0; i < celdasIzq.length; i++) {
            if (celdasIzq[i].classList.contains("oculto")) {
                continue;
            }
            const claseIzq = celdasIzq[i].classList.contains("celda-vacia") ? "vacia" : "";
            const claseDer = celdasDer[i].classList.contains("celda-vacia") ? "vacia" : "";
            filasTabla +=
                "<tr>" +
                '<td class="' + claseIzq + '">' + celdasIzq[i].innerHTML + "</td>" +
                '<td class="' + claseDer + '">' + celdasDer[i].innerHTML + "</td>" +
                "</tr>\n";
        }

        const htmlCompleto =
            '<!DOCTYPE html>\n<html lang="es">\n<head>\n<meta charset="UTF-8">\n' +
            "<title>Informe de comparación - Comparar bases</title>\n<style>\n" +
            'body { font-family: "Segoe UI", Arial, sans-serif; margin: 24px; color: #1f2937; }\n' +
            "h1 { color: #1e3a5f; margin-bottom: 6px; }\n" +
            ".archivos { color: #4b5563; margin-bottom: 16px; }\n" +
            ".resumen { display: flex; gap: 18px; flex-wrap: wrap; margin-bottom: 18px; font-variant-numeric: tabular-nums; }\n" +
            ".dato-resumen { display: inline-flex; align-items: baseline; gap: 5px; }\n" +
            ".valor-resumen { font-size: 1rem; font-weight: bold; color: #18181b; }\n" +
            ".etiqueta-resumen { font-size: 0.85rem; color: #52525b; }\n" +
            "table { width: 100%; border-collapse: collapse; table-layout: fixed; }\n" +
            "th { background: #1e3a5f; color: #fff; padding: 10px; text-align: left; }\n" +
            "td { border: 1px solid #e5e7eb; padding: 8px 10px; vertical-align: top; white-space: pre-wrap; word-break: break-word; }\n" +
            ".num-parrafo { color: #9ca3af; font-size: 0.8rem; margin-right: 6px; }\n" +
            ".texto-eliminado { background: #fecaca; color: #7f1d1d; text-decoration: line-through; }\n" +
            ".texto-agregado { background: #bbf7d0; color: #14532d; text-decoration: underline; }\n" +
            ".vacia { background: #f3f4f6; }\n" +
            "</style>\n</head>\n<body>\n" +
            "<h1>Informe de comparación - Comparar bases</h1>\n" +
            '<div class="archivos">' + nombresTexto + "</div>\n" +
            '<div class="resumen">' + resumenHtml + "</div>\n" +
            "<table><thead><tr><th>Documento original</th><th>Documento a comparar</th></tr></thead>\n" +
            "<tbody>\n" + filasTabla + "</tbody></table>\n</body>\n</html>";

        const blob = new Blob([htmlCompleto], { type: "text/html;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const enlace = document.createElement("a");
        enlace.href = url;
        enlace.download = "informe_comparacion.html";
        document.body.appendChild(enlace);
        enlace.click();
        document.body.removeChild(enlace);
        URL.revokeObjectURL(url);
    }

    if (btnDescargar) {
        btnDescargar.addEventListener("click", descargarInformeHtml);
    }

    /**
     * Alinea las filas y recién entonces muestra el documento al usuario
     * para evitar parpadeos visuales mientras se calculan las alturas.
     */
    function prepararYMostrarDocumento() {
        sincronizarAlturas();
        if (contenedorComparacion) {
            contenedorComparacion.classList.remove("contenido-pendiente");
            contenedorComparacion.classList.add("contenido-listo");
        }
        if (pantallaCargaResultado) {
            pantallaCargaResultado.classList.add("oculto");
        }
    }

    window.addEventListener("load", prepararYMostrarDocumento);
    window.addEventListener("resize", sincronizarAlturas);
    prepararYMostrarDocumento();
    actualizarContador();
})();
