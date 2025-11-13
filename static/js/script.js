let isWaitingResponse = false;
let chatIsOpen = false;
let hasNewMessage = false;

//Función para conectar con el backend Flask
async function respond(message) {
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        });

        if (!response.ok) {
            throw new Error(`Error del servidor: ${response.status}`);
        }

        const data = await response.json();

        if (data.status === 'error') {
            throw new Error(data.error);
        }

        return data.response;
    } catch (error) {
        console.error('Error al conectar con el servidor:', error);
        throw error;
    }
}

function toggleChat() {
    const container = document.getElementById('chatbotContainer');
    const bubble = document.getElementById('chatBubble');
    const badge = document.getElementById('notificationBadge');

    chatIsOpen = !chatIsOpen;

    if (chatIsOpen) {
        container.classList.add('active');
        bubble.classList.add('active');

        // Ocultar badge de notificación
        badge.style.display = 'none';
        hasNewMessage = false;
        // Focus en el input
        setTimeout(() => {
            document.getElementById('chatInput').focus();
        }, 300);
    } else {
        container.classList.remove('active');
        bubble.classList.remove('active');
        // Cambiar icono a chat
        bubble.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="currentColor">
                        <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-2 12H6v-2h12v2zm0-3H6V9h12v2zm0-3H6V6h12v2z"/>
                    </svg>
                `;
    }
}

function addMessage(sender, message) {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;

    const bubbleDiv = document.createElement('div');
    bubbleDiv.className = 'message-bubble';
    bubbleDiv.textContent = message;

    messageDiv.appendChild(bubbleDiv);
    chatHistory.appendChild(messageDiv);

    // Scroll al final
    chatHistory.scrollTop = chatHistory.scrollHeight;

    // Si el chat está cerrado y es un mensaje del bot, mostrar notificación
    if (!chatIsOpen && sender === 'bot' && !hasNewMessage) {
        showNotification();
    }
}

function showNotification() {
    const badge = document.getElementById('notificationBadge');
    badge.style.display = 'flex';
    hasNewMessage = true;
}

function showStatus(message, type = 'success') {
    const statusDiv = document.getElementById('statusMessage');
    statusDiv.className = `status-message status-${type}`;
    statusDiv.textContent = message;
    statusDiv.style.display = 'block';

    // Ocultar después de 3 segundos
    setTimeout(() => {
        statusDiv.style.display = 'none';
    }, 3000);
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    const message = input.value.trim();

    if (!message || isWaitingResponse) return;

    // Deshabilitar input y botón
    isWaitingResponse = true;
    input.disabled = true;
    sendBtn.disabled = true;

    // Agregar mensaje del usuario
    addMessage('user', message);
    input.value = '';

    // Mostrar indicador de escritura
    const typingIndicator = document.getElementById('typingIndicator');
    typingIndicator.style.display = 'block';

    try {
        const response = await respond(message);
        typingIndicator.style.display = 'none';
        addMessage('bot', response);
        showStatus('Mensaje enviado correctamente', 'success');
    } catch (error) {
        typingIndicator.style.display = 'none';
        addMessage('bot', 'Lo siento, ha ocurrido un error al procesar tu mensaje. Por favor, intenta de nuevo.');
        showStatus(`Error: ${error.message}`, 'error');
    } finally {
        // Rehabilitar input y botón
        isWaitingResponse = false;
        input.disabled = false;
        sendBtn.disabled = false;
    }
}

function sendSuggestion(message) {
    if (isWaitingResponse) return;
    document.getElementById('chatInput').value = message;
    sendMessage();
}

function handleEnter(event) {
    if (event.key === 'Enter' && !isWaitingResponse) {
        sendMessage();
    }
}

function clearChat() {
    if (confirm('¿Estás seguro de que quieres limpiar el historial de chat?')) {
        document.getElementById('chatHistory').innerHTML = '';
        showStatus('Chat limpiado', 'success');
        // Agregar mensaje de bienvenida después de limpiar
        setTimeout(() => {
            addMessage('bot', '¡Hola! ¿En qué puedo ayudarte hoy?');
        }, 500);
    }
}

// Verificar conexión con el servidor
async function checkConnection() {
    try {
        const response = await fetch('/health');
        if (response.ok) {
            console.log('✅ Conectado al servidor');
            return true;
        } else {
            console.log('❌ Error de conexión con el servidor');
            return false;
        }
    } catch (error) {
        console.log('❌ Sin conexión al servidor');
        return false;
    }
}

// Mensaje de bienvenida automático después de un tiempo
function showWelcomeMessage() {
    setTimeout(() => {
        if (document.getElementById('chatHistory').children.length === 0) {
            addMessage('bot', '¡Hola! Soy el asistente virtual de Novahub SAS. ¿En qué puedo ayudarte hoy? 😊');
        }
    }, 3000);
}

// Inicialización
window.onload = function () {
    // Verificar conexión
    checkConnection();

    // Mostrar mensaje de bienvenida después de un tiempo si no hay interacción
    showWelcomeMessage();

    // Mostrar notificación inicial después de unos segundos
    setTimeout(() => {
        if (!chatIsOpen) {
            showNotification();
        }
    }, 5000);

    console.log('🤖 Chatbot de Novahub SAS iniciado');
    console.log('💬 Haz clic en la burbuja para empezar a chatear');
};

// Manejo de errores globales
window.addEventListener('error', function (e) {
    console.error('Error global:', e.error);
    showStatus('Ha ocurrido un error inesperado', 'error');
});

// Prevenir el cierre accidental del chat con ESC
document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && chatIsOpen) {
        toggleChat();
    }
});