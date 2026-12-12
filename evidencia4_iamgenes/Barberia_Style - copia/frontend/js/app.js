
// ========================================
// IDENTIFICADOR DEL CLIENTE
// ========================================

const sessionId = "cliente-" + Date.now();


// ========================================
// ELEMENTOS DEL CHATBOT
// ========================================

const formulario = document.getElementById("formulario-chat");
const campoMensaje = document.getElementById("mensaje");
const conversacion = document.getElementById("conversacion");


// ========================================
// ENVÍO DE MENSAJES AL CHATBOT
// ========================================

if (formulario) {

    formulario.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        const mensaje = campoMensaje.value.trim();

        if (!mensaje) return;

        agregarMensaje("Tú", mensaje);

        campoMensaje.value = "";
        campoMensaje.disabled = true;

        const boton = formulario.querySelector("button");
        boton.disabled = true;
        boton.textContent = "Enviando...";

        try {
            const respuesta = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    session_id: sessionId,
                    mensaje: mensaje
                })
            });

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    datos.detail || "No se pudo procesar el mensaje."
                );
            }

            agregarMensaje("Barbería Style", datos.respuesta);

        } catch (error) {
            agregarMensaje("Sistema", "Error: " + error.message);
            console.error(error);

        } finally {
            campoMensaje.disabled = false;
            boton.disabled = false;
            boton.textContent = "Enviar";
            campoMensaje.focus();
        }
    });
}


// ========================================
// MOSTRAR MENSAJES
// ========================================

function agregarMensaje(remitente, mensaje) {

    const parrafo = document.createElement("p");
    const nombre = document.createElement("strong");

    nombre.textContent = remitente + ": ";

    parrafo.appendChild(nombre);
    parrafo.appendChild(document.createTextNode(mensaje));

    if (conversacion) {
        conversacion.appendChild(parrafo);
        conversacion.scrollTop = conversacion.scrollHeight;
    }
}


// ========================================
// CATÁLOGO VISUAL DE CORTES
// ========================================

const tarjetasCorte = document.querySelectorAll(".tarjeta-corte");

const servicioCita = document.getElementById("servicio-cita");
const estiloCita = document.getElementById("estilo-cita");
const seleccionCorte = document.getElementById("seleccion-corte");

tarjetasCorte.forEach((tarjeta) => {

    tarjeta.setAttribute("aria-pressed", "false");

    tarjeta.addEventListener("click", () => {

        // Quitar selección anterior
        tarjetasCorte.forEach((otraTarjeta) => {
            otraTarjeta.classList.remove("seleccionado");
            otraTarjeta.setAttribute("aria-pressed", "false");
        });

        // Marcar tarjeta seleccionada
        tarjeta.classList.add("seleccionado");
        tarjeta.setAttribute("aria-pressed", "true");

        // Guardar servicio y estilo
        if (servicioCita) {
            servicioCita.value = tarjeta.dataset.servicio;
        }

        if (estiloCita) {
            estiloCita.value = tarjeta.dataset.estilo;
        }

        // Mostrar selección
        if (seleccionCorte) {
            seleccionCorte.textContent =
                "Seleccionaste: " + tarjeta.dataset.estilo;
        }
    });
});


// ========================================
// FORMULARIO DE SOLICITUD DE CITAS
// ========================================

const formularioCita = document.getElementById("formulario-cita");

if (formularioCita) {

    formularioCita.addEventListener("submit", async (evento) => {

        evento.preventDefault();

        const nombre = document.getElementById("nombre-cliente").value.trim();

        const servicio = document.getElementById("servicio-cita").value;

        const estilo = document.getElementById("estilo-cita")?.value || "";

        const fecha = document.getElementById("fecha-cita").value;

        const hora = document.getElementById("hora-cita").value;

        const mensajeCita = document.getElementById("mensaje-cita");
        const boton = formularioCita.querySelector("button");

        // Validar que se haya elegido un corte
        if (!servicio) {
            mensajeCita.textContent =
                "Primero selecciona un corte del catálogo.";
            return;
        }

        boton.disabled = true;
        boton.textContent = "Enviando solicitud...";

        mensajeCita.textContent = "";

        try {

            const respuesta = await fetch("/api/citas", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    nombre: nombre,
                    servicio: servicio,
                    fecha: fecha,
                    hora: hora,
                    session_id: sessionId,
                    estilo_corte: estilo
                })
            });

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    datos.detail || "No se pudo enviar la solicitud."
                );
            }

            mensajeCita.textContent =
                "¡Solicitud enviada correctamente! El negocio se comunicará contigo para confirmar la disponibilidad.";

            formularioCita.reset();

            // Limpiar selección visual
            tarjetasCorte.forEach((tarjeta) => {
                tarjeta.classList.remove("seleccionado");
                tarjeta.setAttribute("aria-pressed", "false");
            });

            if (servicioCita) servicioCita.value = "";
            if (estiloCita) estiloCita.value = "";

            if (seleccionCorte) {
                seleccionCorte.textContent =
                    "Todavía no has seleccionado un estilo.";
            }

        } catch (error) {

            mensajeCita.textContent = "Error: " + error.message;
            console.error(error);

        } finally {

            boton.disabled = false;
            boton.textContent = "Solicitar cita";
        }
    });
}


// ========================================
// ANALIZADOR DE CABELLO CON IA
// ========================================

const formularioAnalizador =
    document.getElementById("formulario-analizador");

if (formularioAnalizador) {

    const campoImagen =
        document.getElementById("imagen-cabello");

    const vistaPrevia =
        document.getElementById("vista-previa-cabello");

    const resultadoCabello =
        document.getElementById("resultado-cabello");


    // ========================================
    // VISTA PREVIA DE LA IMAGEN
    // ========================================

    campoImagen.addEventListener("change", () => {

        const archivo = campoImagen.files[0];

        resultadoCabello.textContent = "";

        if (!archivo) {
            vistaPrevia.hidden = true;
            vistaPrevia.removeAttribute("src");
            return;
        }

        if (!["image/jpeg", "image/png", "image/webp"].includes(archivo.type)) {

            campoImagen.value = "";
            vistaPrevia.hidden = true;

            resultadoCabello.textContent =
                "Selecciona una imagen JPG, PNG o WEBP.";

            return;
        }

        vistaPrevia.src = URL.createObjectURL(archivo);
        vistaPrevia.hidden = false;
    });


    // ========================================
    // ENVIAR IMAGEN A LA IA
    // ========================================

    formularioAnalizador.addEventListener("submit", async (evento) => {

        evento.preventDefault();

        const archivo = campoImagen.files[0];

        if (!archivo) {
            resultadoCabello.textContent =
                "Primero selecciona una fotografía.";
            return;
        }

        const boton = formularioAnalizador.querySelector("button");

        const datos = new FormData();

        datos.append("imagen", archivo);
        datos.append("session_id", sessionId);

        boton.disabled = true;
        boton.textContent = "Analizando...";

        resultadoCabello.textContent =
            "La IA está analizando la fotografía...";

        try {

            const respuesta = await fetch("/api/clasificar/cabello", {
                method: "POST",
                body: datos
            });

            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    resultado.detail || "No se pudo analizar la imagen."
                );
            }

            resultadoCabello.textContent =
                `Resultado: ${resultado.nombre_categoria}. ` +
                `Confianza del modelo: ${resultado.confianza}%. ` +
                `${resultado.mensaje}`;

        } catch (error) {

            resultadoCabello.textContent =
                "Error: " + error.message;

            console.error(error);

        } finally {

            boton.disabled = false;
            boton.textContent = "Analizar cabello";
        }
    });
}
