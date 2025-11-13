from flask import Flask, request, render_template, jsonify, session
from flask_mail import Mail, Message
from logica_chatbot import respond, cargar_conversacion, ConversationState
import time
from dotenv import load_dotenv
import os
from datetime import timedelta

load_dotenv()

app = Flask(__name__)

# Configurar clave secreta para las sesiones
app.secret_key = os.getenv('SECRET_KEY')
if not app.secret_key:
    raise RuntimeError("Falta SECRET_KEY en .env")

# Configuración de Flask-Mail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = f"Novahub - Nuevo Cliente <{os.getenv('MAIL_USERNAME')}>"

# Inicializar Flask-Mail
mail = Mail(app)

# Configurar carpetas
app.template_folder = 'templates'
app.static_folder = 'static'

# Diccionario para almacenar estados de conversación por sesión
conversation_states = {}

@app.route('/')
def index():
    """Ruta principal que carga la plantilla HTML"""
    # Generar ID de sesión si no existe
    if 'session_id' not in session:
        session['session_id'] = os.urandom(16).hex()
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Endpoint para manejar mensajes del chatbot con manejo de estado"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        
        if not user_message:
            return jsonify({'error': 'Mensaje vacío'}), 400
        
        # Obtener o crear ID de sesión
        session_id = session.get('session_id')
        if not session_id:
            session_id = os.urandom(16).hex()
            session['session_id'] = session_id
        
        # Obtener o crear estado de conversación para esta sesión
        if session_id not in conversation_states:
            conversation_states[session_id] = ConversationState(session_id=session_id)
        
        conv_state = conversation_states[session_id]
        
        # Simular delay de procesamiento, esto es opcional
        time.sleep(0.5)
        
        # Usar función respond con estado y pasar mail
        bot_response, updated_state = respond(user_message, conv_state)
        
        # Actualizar estado
        conversation_states[session_id] = updated_state
        
        # Depuración: Imprimir estado actual
        print(f"DEBUG: Sesión {session_id}, Estado: {updated_state.estado}, Mensaje: {user_message}")
        
        # Preparar información adicional para el frontend
        response_data = {
            'response': bot_response,
            'status': 'success',
            'conversation_state': updated_state.estado,
            'session_id': session_id
        }
        
        # Si la conversación está completa, incluir el ID de conversación guardado
        if updated_state.estado == 'completado':
            response_data['conversation_saved_id'] = updated_state.session_id
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"DEBUG: Error en /chat: {str(e)}")
        return jsonify({
            'error': f'Error en el servidor: {str(e)}',
            'status': 'error'
        }), 500

@app.route('/test_email', methods=['GET'])
def test_email():
    """Endpoint para probar el envío de correos"""
    try:
        msg = Message(
            subject="Prueba de correo - Novahub",
            recipients=['conniideangelferia@gmail.com'],
            body="Este es un correo de prueba desde Flask-Mail."
        )
        mail.send(msg)
        print("DEBUG: Correo de prueba enviado exitosamente a conniideangelferia@gmail.com")
        return jsonify({'status': 'Correo de prueba enviado'})
    except Exception as e:
        print(f"DEBUG: Error al enviar correo de prueba: {str(e)}")
        return jsonify({'status': 'Error al enviar correo', 'error': str(e)}), 500

@app.route('/reset_conversation', methods=['POST'])
def reset_conversation():
    """Endpoint para reiniciar una conversación"""
    try:
        session_id = session.get('session_id')
        if session_id and session_id in conversation_states:
            # Eliminar estado anterior
            del conversation_states[session_id]
        
        # Crear nuevo ID de sesión
        new_session_id = os.urandom(16).hex()
        session['session_id'] = new_session_id
        
        return jsonify({
            'status': 'success',
            'message': 'Conversación reiniciada',
            'new_session_id': new_session_id
        })
    except Exception as e:
        print(f"DEBUG: Error en /reset_conversation: {str(e)}")
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/health')
def health():
    """Endpoint para verificar el estado del servidor"""
    return jsonify({
        'status': 'ok', 
        'message': 'Servidor funcionando correctamente',
        'active_sessions': len(conversation_states)
    })

@app.route('/session_info')
def session_info():
    """Endpoint para obtener información de la sesión actual (para debugging)"""
    session_id = session.get('session_id')
    if session_id and session_id in conversation_states:
        state = conversation_states[session_id]
        return jsonify({
            'session_id': session_id,
            'estado': state.estado,
            'tipo_solicitud': state.tipo_solicitud,
            'pregunta_actual': state.pregunta_actual,
            'total_mensajes': len(state.historial_mensajes)
        })
    return jsonify({
        'session_id': session_id,
        'message': 'No hay conversación activa'
    })

# Limpiar sesiones inactivas periódicamente
@app.before_request
def cleanup_old_sessions():
    """Limpia sesiones antiguas para liberar memoria"""
    import random
    if random.random() < 0.05:  # 5% de las veces
        max_sessions = 100
        if len(conversation_states) > max_sessions:
            sorted_sessions = sorted(
                conversation_states.items(),
                key=lambda x: x[1].fecha_inicio,
                reverse=True
            )
            conversation_states.clear()
            for session_id, state in sorted_sessions[:50]:
                conversation_states[session_id] = state

if __name__ == '__main__':
    # Crear carpetas si no existen
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    os.makedirs('conversaciones_clientes', exist_ok=True)
    
    print("🚀 Iniciando servidor Flask con manejo de sesiones...")
    print("📁 Estructura de carpetas creada")
    print("💾 Carpeta de conversaciones lista")
    
    if os.environ.get('FLASK_ENV') != 'production':
        print("\n🌐 Aplicación disponible en: http://localhost:5000")
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        port = int(os.environ.get('PORT', 5000))
        app.run(host='0.0.0.0', port=port)