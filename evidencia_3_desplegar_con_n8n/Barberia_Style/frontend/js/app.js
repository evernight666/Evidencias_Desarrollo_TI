
// ========================================
// ELEMENTOS DEL CHATBOT
// ========================================

const formulario = document.getElementById("formulario-chat");
const campoMensaje = document.getElementById("mensaje");
const conversacion = document.getElementById("conversacion");

const sessionId = "cliente-" + Date.now();


// ========================================
// ENVÍO DE MENSAJES AL CHATBOT
// ========================================

formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    const mensaje = campoMensaje.value.trim();

    if (!mensaje) {
        return;
    }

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


// ========================================
// MOSTRAR MENSAJES
// ========================================

function agregarMensaje(remitente, mensaje) {
    const parrafo = document.createElement("p");
    const nombre = document.createElement("strong");

    nombre.textContent = remitente + ": ";

    parrafo.appendChild(nombre);
    parrafo.appendChild(
        document.createTextNode(mensaje)
    );

    conversacion.appendChild(parrafo);
    conversacion.scrollTop = conversacion.scrollHeight;
}


// ========================================
// FORMULARIO DE SOLICITUD DE CITAS
// ========================================

const formularioCita = document.getElementById("formulario-cita");

if (formularioCita) {

    formularioCita.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        const nombre = document.getElementById("nombre-cliente").value.trim();
        const servicio = document.getElementById("servicio-cita").value;
        const fecha = document.getElementById("fecha-cita").value;
        const hora = document.getElementById("hora-cita").value;

        const mensajeCita = document.getElementById("mensaje-cita");
        const boton = formularioCita.querySelector("button");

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
                    hora: hora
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

        } catch (error) {
            mensajeCita.textContent = "Error: " + error.message;
            console.error(error);

        } finally {
            boton.disabled = false;
            boton.textContent = "Solicitar cita";
        }
    });
}
