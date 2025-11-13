import nltk
import re
import json
import sqlite3
import secrets
from datetime import datetime, timedelta
from spellchecker import SpellChecker
from flask import Flask, request, session
from flask_mail import Mail, Message
from dotenv import load_dotenv
from flask import render_template
import os


app = Flask(__name__)
app.secret_key = 'tu_clave_secreta'  # Necesaria para sesiones

load_dotenv()

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_USERNAME')

mail = Mail(app)

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
spell = SpellChecker(language='es')

# Configuración de la base de datos SQLite
DATABASE = 'conversaciones.db'

# EMAIL DE LA EMPRESA 
EMAIL_EMPRESA = 'conniideangelferia@gmail.com'  

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute('PRAGMA journal_mode=WAL;')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS conversaciones
                 (session_id TEXT PRIMARY KEY,
                  estado TEXT,
                  tipo_solicitud TEXT,
                  fecha_inicio TEXT,
                  fecha_actualizacion TEXT,
                  datos_recolectados TEXT,
                  opcion_contacto TEXT,
                  historial_mensajes TEXT,
                  progreso_cotización TEXT,
                  timestamp_confirmacion TEXT,
                  campo_a_corregir TEXT,
                  respuesta_pendiente TEXT)''')
    conn.commit()
    conn.close()

init_db()

secciones = {
    'saludo': '¡Hola! ¡Qué gusto saludarte! 😄 Estoy listo para ayudarte con cualquier inquietud. ¿En qué te puedo apoyar hoy?',
    'nombre': '¡Qué gusto que quieras saber más sobre nosotros!\nSomos Novahub SAS, una empresa apasionada por crear soluciones tecnológicas innovadoras con inteligencia artificial y software.\n¿En qué más te podemos ayudar? 😊',
    'contacto': '¡Claro, aquí tienes cómo contactarnos!\nPuedes escribirnos a novahubsdc@gmail.com o llamarnos al 3014262969. Estamos disponibles de lunes a viernes de 8:00 AM a 6:00 PM.\n¡Esperamos tu mensaje! 😊',
    'mision': 'Nuestra misión en Novahub SAS es crear soluciones innovadoras con inteligencia artificial y software que se ajusten perfectamente a lo que necesitan las empresas. Combinamos investigación, desarrollo e innovación para impulsar la transformación digital y la competitividad de nuestros clientes.',
    'vision': 'En Novahub, queremos ser líderes nacionales e internacionales en soluciones tecnológicas avanzadas, usando inteligencia artificial, IoT, y más, para ser un referente en innovación y transformación digital.',
    'valores': 'Buscamos la innovación con soluciones disruptivas, la excelencia para superar tus expectativas, la colaboración en equipo, el compromiso con resultados, la ética y transparencia en todo lo que hacemos, la orientación al cliente con soluciones a tu medida, y la sostenibilidad para un futuro mejor.',
    'servicios': '¡Tenemos mucho que ofrecerte en Novahub SAS!\nDesplegamos soluciones con inteligencia artificial, aplicaciones en la nube, apps móviles, desarrollo web, soluciones IoT, impresión 3D, asesoría en I+D+i, consultorías de ingeniería, y hasta diseño de tarjetas PCB. Todo pensado para que tu empresa crezca con tecnología de vanguardia.',
    'proceso_desarrollo': 'Empezamos con una reunión para entender tus necesidades, planificamos con entregables claros, desarrollamos en ciclos cortos de 2-4 semanas con revisiones constantes, hacemos pruebas para asegurar calidad, entregamos versiones funcionales poco a poco, y terminamos con un producto optimizado y soporte continuo.',
    'precios': 'En Novahub ofrecemos opciones flexibles: cobro por hora para consultorías o proyectos pequeños, precio fijo para proyectos completos, precios según la complejidad para cosas como IA o IoT, o un modelo combinado. Todo lo ajustamos a tu presupuesto para que sea justo.',
    'soporte': '¡Estamos listos para apoyarte!\nEn Novahub ofrecemos soporte técnico de 6 meses o un año según el acuerdo, ya sea remoto o presencial. Estamos disponibles de lunes a viernes, de 8:00 AM a 12:00 PM y de 2:00 PM a 6:00 PM.',
    'horarios': 'Nuestro horario de atención es de lunes a viernes, de 8:00 AM a 12:00 PM y de 2:00 PM a 6:00 PM. ¡Estamos aquí para ayudarte! 😊',
    'fundacion': '¡Buena curiosidad!\nNovahub SAS nació en 2024, somos una empresa joven pero con un equipo súper experimentado en tecnologías innovadoras. ¡Listos para llevar tus proyectos al siguiente nivel! \n¿Qué más quieres saber? 😊',
    'asesor': '¡Puedes hablar directamente con un asesor de Novahub por correo (novahubsdc@gmail.com) o al teléfono 3014262969, de 8 am a 12 pm y de 2 pm a 6:00 PM de lunes a viernes.\nTe daremos una atención personalizada para cualquier consulta.😊'
}

PREGUNTAS_COTIZACION = [
    {
        'id': 'tipo_proyecto',
        'pregunta': 'Para darte una cotización, te haré algunas preguntas para que un miembro de nuestro equipo las evalúe y se ponga en contacto contigo. Podrás corregir cualquier información al final.\nEscbire "salir" para cancelar el proceso de cotización.\n\nPrimero, ¿qué tipo de proyecto necesitas?\n\nPor ejemplo:\n- Aplicación móvil\n- Sitio web\n- Sistema con IA\n- Solución IoT\n- Implemntación de tarjetas PCB\n- Otro (especifica)',
        'validacion': lambda x: len(x.strip()) >= 3,
        'error': 'Por favor, describe brevemente el tipo de proyecto que necesitas (mínimo 3 caracteres).'
    },
    {
        'id': 'descripcion',
        'pregunta': '¡Excelente! Ahora cuéntame más detalles: ¿Qué funcionalidades o características específicas necesitas en tu proyecto?',
        'validacion': lambda x: len(x.strip()) > 10,
        'error': 'Necesito un poco más de información sobre las funcionalidades que deseas (mínimo 10 caracteres).'
    },
    {
        'id': 'plazo',
        'pregunta': '¿Tienes algún plazo o fecha límite para este proyecto? (Ejemplo: "En 2 meses", "Lo antes posible", "Flexible")',
        'validacion': lambda x: len(x.strip()) > 2,
        'error': 'Por favor, indícame tu plazo estimado (mínimo 3 caracteres).'
    },
    {
        'id': 'presupuesto',
        'pregunta': '¿Tienes un presupuesto estimado para este proyecto? Esto nos ayudará a ajustar mejor nuestra propuesta.\n(Si no estás seguro, puedes decir "flexible" o "necesito asesoría")',
        'validacion': lambda x: len(x.strip()) > 2,
        'error': 'Por favor, comparte tu presupuesto estimado o indica si necesitas asesoría (mínimo 3 caracteres).'
    },
    {
        'id': 'contacto_nombre',
        'pregunta': '¡Casi terminamos! ¿Cuál es tu nombre completo?',
        'validacion': lambda x: len(x.strip()) > 3,
        'error': 'Por favor, indícame tu nombre completo (mínimo 3 caracteres).'
    },
    {
        'id': 'contacto_telefono',
        'pregunta': '¿Cuál es tu número de teléfono?',
        'validacion': lambda x: re.match(r'^\d{10}$', x),
        'error': 'Por favor, proporciona un número de teléfono válido (10 dígitos, solo números).'
    },
    {
        'id': 'contacto_email',
        'pregunta': '¿Y tu correo electrónico?',
        'validacion': lambda x: re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', x),
        'error': 'Por favor, proporciona un correo electrónico válido.'
    }
]

OPCIONES_CONTACTO = {
    '1': 'Reunión virtual',
    '2': 'Llamada telefónica',
    '3': 'Reunión presencial',
    '4': 'Correo electrónico'
}

palabras_clave = {
    'cotizacion': {
        'palabras': ['cotizacion', 'cotización', 'presupuesto', 'cotizar', 'cotisacion', 'cotizasion', 'presupesto'],
        'seccion': 'cotizacion',
        'prioridad': 10
    },
    'precios': {
        'palabras': ['precios', 'costo', 'costos', 'tarifas', 'tarifa', 'valor', 'valores', 'manejan los precios', 'como cobran', 'que cobran', 'precio proyecto', 'precio del proyecto', 'cuanto', 'cuánto', 'cuesta', 'costar', 'saber el precio', 'conocer precio', 'precio para'],
        'seccion': 'precios',
        'prioridad': 10
    },
    'asesor': {
        'palabras': ['asesor', 'asesoramiento', 'persona', 'consultor', 'asesoria', 'asesoría', 'reunión', 'reunion', 'cita', 'hablar con alguien', 'contactar persona'],
        'seccion': 'asesor',
        'prioridad': 7
    },
    'servicios': {
        'palabras': ['servicios', 'servicioz', 'productos', 'ofrece', 'ofrecen', 'hacen', 'trabajan', 'tecnologia', 'tecnologías', 'soluciones', 'apps', 'aplicaciones', 'ia', 'iot', 'servisios'],
        'seccion': 'servicios',
        'prioridad': 8
    },
    'soporte': {
        'palabras': ['soporte', 'ayuda', 'mantenimiento', 'falla', 'problema', 'error', 'asistencia', 'apoyo', 'solucion', 'solución'],
        'seccion': 'soporte',
        'prioridad': 8
    },
    'proceso_desarrollo': {
        'palabras': ['proceso', 'desarrollo', 'metodologia', 'metodología', 'como trabajan', 'cómo trabajan', 'metodo', 'proseso', 'metodología', 'trabajar'],
        'seccion': 'proceso_desarrollo',
        'prioridad': 6
    },
    'contacto': {
        'palabras': ['contacto', 'telefono', 'email', 'correo', 'contactar', 'teléfono', 'correos', 'comunicar', 'escribir'],
        'seccion': 'contacto',
        'prioridad': 6
    },
    'mision': {
        'palabras': ['mision', 'misión', 'objetivo', 'mizion', 'proposito', 'propósito'],
        'seccion': 'mision',
        'prioridad': 4
    },
    'vision': {
        'palabras': ['vision', 'visión', 'meta', 'vizion', 'futuro'],
        'seccion': 'vision',
        'prioridad': 4
    },
    'valores': {
        'palabras': ['valores', 'principios', 'filosofia', 'filosofía', 'valorez', 'cultura'],
        'seccion': 'valores',
        'prioridad': 4
    },
    'nombre': {
        'palabras': ['informacion', 'información', 'nombre', 'quien', 'quienes', 'dedica', 'acerca', 'sobre', 'informasion', 'empresa', 'novahub'],
        'seccion': 'nombre',
        'prioridad': 4
    },
    'horarios': {
        'palabras': ['horario', 'jornada', 'disponibilidad', 'horas', 'orario', 'atencion', 'atención'],
        'seccion': 'horarios',
        'prioridad': 4
    },
    'fundacion': {
        'palabras': ['fundada', 'fundacion', 'fundación', 'cuando', 'origen', 'fundasion', 'creada', 'inicio'],
        'seccion': 'fundacion',
        'prioridad': 4
    },
    'saludo': {
        'palabras': ['hi', 'hola', 'buenas', 'buenos', 'saludos', 'hey', 'hello', 'ola', 'hla', 'buen', 'tardes', 'días', 'dia'],
        'seccion': 'saludo',
        'prioridad': 2
    }
}

class ConversationState:
    def __init__(self, session_id=None):
        self.session_id = session_id or secrets.token_hex(16)
        self.estado = 'inicial'
        self.tipo_solicitud = None
        self.pregunta_actual = 0
        self.datos_recolectados = {}
        self.opcion_contacto = None
        self.historial_mensajes = []
        self.fecha_inicio = datetime.now().isoformat()
        self.campo_a_corregir = None
        self.respuesta_pendiente = None
        self.timestamp_confirmacion = None
    
    def agregar_mensaje(self, usuario, mensaje):
        self.historial_mensajes.append({
            'timestamp': datetime.now().isoformat(),
            'usuario': usuario,
            'mensaje': mensaje
        })
    
    def guardar_dato(self, campo, valor):
        print(f"Guardando dato: {campo} = {valor}")
        self.datos_recolectados[campo] = valor
    
    def guardar_opcion_contacto(self, opcion):
        print(f"Guardando opcion_contacto: {opcion}")
        self.opcion_contacto = opcion
    
    def siguiente_pregunta(self):
        self.pregunta_actual += 1
    
    def esta_completo(self):
        return self.pregunta_actual >= len(PREGUNTAS_COTIZACION)
    
    def to_dict(self):
        return {
            'session_id': self.session_id,
            'estado': self.estado,
            'tipo_solicitud': self.tipo_solicitud,
            'fecha_inicio': self.fecha_inicio,
            'fecha_actualizacion': datetime.now().isoformat(),
            'datos_recolectados': self.datos_recolectados,
            'opcion_contacto': self.opcion_contacto,
            'historial_mensajes': self.historial_mensajes,
            'progreso_cotización': f"{self.pregunta_actual}/{len(PREGUNTAS_COTIZACION)}" if self.tipo_solicitud == 'cotizacion' else 'N/A',
            'timestamp_confirmacion': self.timestamp_confirmacion,
            'campo_a_corregir': self.campo_a_corregir,
            'respuesta_pendiente': self.respuesta_pendiente
        }
    
    def guardar_conversacion(self):
        """Guarda la conversación en la base de datos SQLite"""
        try:
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            data = self.to_dict()
            c.execute('''INSERT OR REPLACE INTO conversaciones
                         (session_id, estado, tipo_solicitud, fecha_inicio, fecha_actualizacion,
                          datos_recolectados, opcion_contacto, historial_mensajes, progreso_cotización,
                          timestamp_confirmacion, campo_a_corregir, respuesta_pendiente)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                      (data['session_id'], data['estado'], data['tipo_solicitud'], data['fecha_inicio'],
                       data['fecha_actualizacion'], json.dumps(data['datos_recolectados']),
                       data['opcion_contacto'], json.dumps(data['historial_mensajes']),
                       data['progreso_cotización'], data['timestamp_confirmacion'],
                       data['campo_a_corregir'], data['respuesta_pendiente']))
            conn.commit()
            conn.close()
            print(f"Conversación guardada: {self.session_id}, estado: {self.estado}")
        except Exception as e:
            print(f"Error al guardar conversación {self.session_id}: {e}")

def preprocess_text(text):
    text = text.lower()
    text = re.sub(r'[^\w\s¿?¡!]', '', text)
    words = text.split()
    
    palabras_tecnicas = ['servicios', 'servisios', 'servicio', 'servicioz', 'producto', 
                        'ofrece', 'ofrecen', 'hacen', 'trabajan', 'tecnologia', 
                        'apps', 'ia', 'iot', 'software', 'novahub']
    
    corrected_words = []
    for word in words:
        if word in palabras_tecnicas:
            corrected_words.append(word)
        else:
            correction = spell.correction(word)
            corrected_words.append(correction if correction is not None else word)
    
    return ' '.join(corrected_words)

def detect_keywords(text):
    text_lower = text.lower()
    text_words = text_lower.split()
    detected_sections = {}
    
    for categoria, info in palabras_clave.items():
        score = 0
        coincidencias_encontradas = []
        
        for palabra in info['palabras']:
            if palabra in text_lower and len(palabra.split()) > 1:
                score += 3
                coincidencias_encontradas.append(palabra)
            elif ' ' not in palabra:
                for word in text_words:
                    if (palabra == word or 
                        (len(palabra) > 3 and palabra in word) or 
                        (len(word) > 3 and word in palabra)):
                        score += 1
                        coincidencias_encontradas.append(palabra)
                        break
        if score > 0:
            detected_sections[info['seccion']] = {
                'prioridad': info['prioridad'],
                'score': score,
                'coincidencias': coincidencias_encontradas
            }
    return detected_sections

def generate_response(detected_sections):
    if not detected_sections:
        return "¡Ups, parece que tu pregunta no está clara! 😅 \nIntenta escribirla de nuevo con más detalles, por ejemplo, '¿Qué servicios ofrece Novahub?' o '¿Cómo contacto un asesor?'."
    
    sorted_sections = sorted(detected_sections.items(), 
                           key=lambda x: (x[1]['prioridad'] * x[1]['score']), 
                           reverse=True)
    
    if len(sorted_sections) == 1 and sorted_sections[0][0] == 'saludo':
        return secciones['saludo']
    
    all_sections = [s for s, info in sorted_sections]
    
    if ('saludo' in all_sections and 
        len([s for s in all_sections if s != 'saludo']) == 1 and
        sorted_sections[0][1]['prioridad'] >= 8):
        
        main_section = [s for s in all_sections if s != 'saludo'][0]
        return f"¡Hola! 😊 {secciones[main_section]}"
    
    if any(seccion in ['cotizacion', 'precios'] for seccion in all_sections):
        cotiz_score = detected_sections.get('cotizacion', {}).get('score', 0)
        precios_score = detected_sections.get('precios', {}).get('score', 0)
        
        if cotiz_score >= precios_score and 'cotizacion' in all_sections:
            if 'servicios' in all_sections:
                return f"{secciones['servicios']}\n\n{secciones['cotizacion']}"
            else:
                return secciones['cotizacion']
        elif 'precios' in all_sections:
            return secciones['precios']
    
    if 'soporte' in all_sections:
        return secciones['soporte']
    
    if 'asesor' in all_sections and not any(s in ['cotizacion', 'precios', 'soporte'] for s in all_sections):
        return secciones['asesor']
    
    if 'servicios' in all_sections:
        return secciones['servicios']
    
    main_section = sorted_sections[0][0]
    return secciones[main_section]

def respond(user_input, conversation_state=None):
    """Función principal del chatbot con guardado incremental en SQLite"""
    print(f"=== DEBUG ===")
    print(f"Mensaje: '{user_input}'")
    print(f"Estado actual: '{conversation_state.estado if conversation_state else 'None'}'")
    print(f"Session ID: '{conversation_state.session_id if conversation_state else 'None'}'")
    print(f"=============")
    
    if not user_input or not user_input.strip():
        return "Por favor, escribe tu pregunta para poder ayudarte. 😊", conversation_state
    
    if conversation_state is None:
        conversation_state = ConversationState()
        print(f"Nuevo estado creado: {conversation_state.session_id}")
    
    conversation_state.agregar_mensaje('usuario', user_input)
    
    if conversation_state.estado == 'preguntando_resumen':
        if user_input.lower().strip() in ['sí', 'si', 'sí, quiero', 'ver resumen', 'sí por favor']:
            conversation_state.estado = 'confirmando_resumen'
            response = f"""📋 Resumen de tu solicitud:\n
- Tipo de proyecto: {conversation_state.datos_recolectados.get('tipo_proyecto', 'No especificado')}\n
- Descripción: {conversation_state.datos_recolectados.get('descripcion', 'No especificado')}\n
- Plazo: {conversation_state.datos_recolectados.get('plazo', 'No especificado')}\n
- Presupuesto: {conversation_state.datos_recolectados.get('presupuesto', 'No especificado')}\n
- Nombre: {conversation_state.datos_recolectados.get('contacto_nombre', 'No especificado')}\n
- Teléfono: {conversation_state.datos_recolectados.get('contacto_telefono', 'No especificado')}\n
- Correo: {conversation_state.datos_recolectados.get('contacto_email', 'No especificado')}\n
¿Es correcta esta información? Responde 'sí' para confirmar o 'no' para corregir. 😊\n\nSi tienes más dudas, por favor responde la pregunta anterior para que pueda ayudarte con otras consultas."""
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
        else:
            conversation_state.estado = 'completado'
            conversation_state.timestamp_confirmacion = datetime.now().isoformat()
            response = f"¡Perfecto! Un miembro de nuestro equipo se pondrá en contacto contigo pronto a través de {conversation_state.opcion_contacto or 'No especificado'}.\n¡Gracias por confiar en Novahub! 😊"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            enviar_conversacion_por_email(conversation_state)
            return response, conversation_state
    
    if conversation_state.estado == 'confirmando_resumen':
        if user_input.lower().strip() in ['sí', 'si', 'ok', 'correcto']:
            conversation_state.estado = 'completado'
            conversation_state.timestamp_confirmacion = datetime.now().isoformat()
            response = f"¡Perfecto! Un miembro de nuestro equipo se pondrá en contacto contigo pronto a través de {conversation_state.opcion_contacto or 'No especificado'}. ¡Gracias por confiar en Novahub! 😊\n"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            enviar_conversacion_por_email(conversation_state)  # ENVIAR EMAIL AQUÍ
            return response, conversation_state
        elif user_input.lower().strip() in ['no', 'corregir']:
            conversation_state.estado = 'corrigiendo_dato'
            response = f"¡Entendido! ¿Qué dato deseas corregir?\nPor favor, selecciona una opción con un número:\n1. Tipo de proyecto\n2. Descripción\n3. Plazo\n4. Presupuesto\n5. Nombre\n6. Teléfono\n7. Correo electrónico"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
        else:
            response = "Por favor, responde con 'sí' para confirmar o 'no' para corregir. 😊"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
    
    if conversation_state.estado == 'corrigiendo_dato':
        campo_map = {
            '1': 'tipo_proyecto',
            '2': 'descripcion',
            '3': 'plazo',
            '4': 'presupuesto',
            '5': 'contacto_nombre',
            '6': 'contacto_telefono',
            '7': 'contacto_email'
        }
        if user_input in campo_map:
            conversation_state.campo_a_corregir = campo_map[user_input]
            for pregunta in PREGUNTAS_COTIZACION:
                if pregunta['id'] == conversation_state.campo_a_corregir:
                    response = pregunta['pregunta']
                    conversation_state.estado = 'recolectando_correccion'
                    conversation_state.agregar_mensaje('bot', response)
                    conversation_state.guardar_conversacion()
                    return response, conversation_state
        else:
            response = "Por favor, selecciona una opción válida (1-7). 😊\n1. Tipo de proyecto\n2. Descripción\n3. Plazo\n4. Presupuesto\n5. Nombre\n6. Teléfono\n7. Correo electrónico"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
    
    if conversation_state.estado == 'recolectando_correccion':
        for pregunta in PREGUNTAS_COTIZACION:
            if pregunta['id'] == conversation_state.campo_a_corregir:
                if pregunta['validacion'](user_input):
                    conversation_state.guardar_dato(pregunta['id'], user_input)
                    conversation_state.estado = 'preguntando_resumen'
                    response = f"¡Dato actualizado!\n¿Deseas ver el resumen actualizado de tu solicitud? Responde 'sí' o 'no'. 😊"
                    conversation_state.agregar_mensaje('bot', response)
                    conversation_state.guardar_conversacion()
                    return response, conversation_state
                else:
                    response = pregunta['error']
                    conversation_state.agregar_mensaje('bot', response)
                    conversation_state.guardar_conversacion()
                    return response, conversation_state
    
    if conversation_state.estado == 'seleccionando_opcion':
        opcion = user_input.strip()
        if opcion in OPCIONES_CONTACTO:
            conversation_state.guardar_opcion_contacto(OPCIONES_CONTACTO[opcion])
            conversation_state.estado = 'preguntando_resumen'
            response = f"¡Entendido! ✅\nHas seleccionado {OPCIONES_CONTACTO[opcion]}. Un miembro de nuestro equipo se pondrá en contacto contigo pronto.\n¿Deseas ver el resumen de tu solicitud de cotización? Responde con un 'sí' o un 'no', por favor. 😊"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
        else:
            response = "Por favor, selecciona una opción válida (1, 2, 3 o 4). 😊\n\n🤝 Opciones para continuar:\n1️⃣ Agendar reunión virtual - Podemos coordinar una videollamada.\n2️⃣ Llamada telefónica - Te contactamos al número proporcionado.\n3️⃣ Reunión presencial - Nos encontramos en nuestras oficinas.\n4️⃣ Correo electrónico - Te enviamos la propuesta por correo."
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
    
    if conversation_state.estado == 'recolectando_info':
        print(f"Recolectando info, pregunta_actual: {conversation_state.pregunta_actual}, input: {user_input}")
        pregunta_actual = PREGUNTAS_COTIZACION[conversation_state.pregunta_actual]
        
        if user_input.lower().strip() in ['cancelar', 'salir', 'detener']:
            conversation_state.estado = 'inicial'
            conversation_state.pregunta_actual = 0
            conversation_state.datos_recolectados = {}
            response = "¡Entendido! He cancelado el proceso de cotización. 😊\n¿En qué más puedo ayudarte?"
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
        
        if user_input.lower().strip() in ['saltar', 'omitir'] and pregunta_actual['id'] in ['plazo', 'presupuesto']:
            conversation_state.guardar_dato(pregunta_actual['id'], 'No especificado')
            conversation_state.siguiente_pregunta()
        elif pregunta_actual['validacion'](user_input):
            conversation_state.guardar_dato(pregunta_actual['id'], user_input)
            conversation_state.siguiente_pregunta()
            response = f"¡Perfecto! He registrado: {user_input}"
        else:
            response = pregunta_actual['error']
            conversation_state.agregar_mensaje('bot', response)
            conversation_state.guardar_conversacion()
            return response, conversation_state
        
        if conversation_state.esta_completo():
            conversation_state.estado = 'seleccionando_opcion'
            response = f"""¡Excelente! ✅ He registrado toda tu información.\n
🤝 Opciones para continuar:\n
1️⃣ Agendar reunión virtual - Podemos coordinar una videollamada.\n
2️⃣ Llamada telefónica - Te contactamos al {conversation_state.datos_recolectados.get('contacto_telefono', 'No especificado')}\n
3️⃣ Reunión presencial - Nos encontramos en nuestras oficinas\n
4️⃣ Correo electrónico - Te enviamos la propuesta a {conversation_state.datos_recolectados.get('contacto_email', 'No especificado')}\n
Un asesor revisará tu solicitud y se pondrá en contacto contigo dentro de las próximas 24 horas.\n¿Qué opción prefieres? Selecciona un número (1-4)."""
        else:
            siguiente = PREGUNTAS_COTIZACION[conversation_state.pregunta_actual]
            response += f"\n\n{siguiente['pregunta']}"
        
        conversation_state.agregar_mensaje('bot', response)
        conversation_state.guardar_conversacion()
        return response, conversation_state
    
    if conversation_state.estado == 'completado':
        new_state = ConversationState()
        response = "Un placer poder ayudarte.\nTu conversación anterior ha finalizado. Estoy iniciando una nueva para ti.\n¿En qué te puedo ayudar? 😊"
        new_state.agregar_mensaje('bot', response)
        new_state.guardar_conversacion()
        print(f"Nueva conversación iniciada desde estado completado: {new_state.session_id}")
        return response, new_state
    
    processed_input = preprocess_text(user_input)
    detected_sections = detect_keywords(processed_input)
    
    if any(seccion in ['cotizacion'] for seccion in detected_sections):
        conversation_state.estado = 'recolectando_info'
        conversation_state.tipo_solicitud = 'cotizacion'
        conversation_state.pregunta_actual = 0
        primera_pregunta = PREGUNTAS_COTIZACION[0]
        response = primera_pregunta['pregunta']
        conversation_state.agregar_mensaje('bot', response)
        conversation_state.guardar_conversacion()
        return response, conversation_state
    
    response = generate_response(detected_sections)
    conversation_state.agregar_mensaje('bot', response)
    conversation_state.guardar_conversacion()
    return response, conversation_state

def enviar_conversacion_por_email(conversation_state):
    try:
        if not conversation_state.datos_recolectados:
            print(f"No hay datos recolectados para enviar. Session: {conversation_state.session_id}")
            return
        
        print(f"📧 Intentando enviar email para sesión: {conversation_state.session_id}")
        print(f"📊 Datos recolectados: {conversation_state.datos_recolectados}")
        
        #El email va al correo de la EMPRESA, no del cliente
        msg = Message(
            subject=f"Nueva Solicitud de Cotización - Cliente: {conversation_state.datos_recolectados.get('contacto_nombre', 'Sin nombre')}",
            recipients=[EMAIL_EMPRESA],  
            reply_to=conversation_state.datos_recolectados.get('contacto_email', None) 
        )
        
        try:
            msg.html = render_template('email_template.html', 
                                     historial=conversation_state.historial_mensajes,
                                     session_id=conversation_state.session_id,
                                     datos=conversation_state.datos_recolectados,
                                     opcion_contacto=conversation_state.opcion_contacto)
            print("Usando plantilla HTML para el email")
        except Exception as e:
            print(f"No se encontró plantilla HTML, usando formato de texto: {e}")
            msg.body = generar_email_texto(conversation_state)
        
        mail.send(msg)
        print(f"✅ Correo enviado exitosamente a {EMAIL_EMPRESA} para la sesión {conversation_state.session_id}")
        
    except Exception as e:
        print(f"ERROR al enviar correo para la sesión {conversation_state.session_id}: {e}")
        import traceback
        print(f"Traceback completo:\n{traceback.format_exc()}")

def generar_email_texto(conversation_state):

    datos = conversation_state.datos_recolectados
    
    email_body = f"""
═══════════════════════════════════════════════════════
    NUEVA SOLICITUD DE COTIZACIÓN - NOVAHUB
═══════════════════════════════════════════════════════

⭐⭐⭐ RESUMEN DE LA SOLICITUD ⭐⭐⭐
───────────────────────────────────────────────────────

👤 CLIENTE:              {datos.get('contacto_nombre', 'No especificado')}
📧 EMAIL:                {datos.get('contacto_email', 'No especificado')}
📱 TELÉFONO:             {datos.get('contacto_telefono', 'No especificado')}

💼 TIPO DE PROYECTO:     {datos.get('tipo_proyecto', 'No especificado')}

📝 DESCRIPCIÓN:
{datos.get('descripcion', 'No especificado')}

⏰ PLAZO:                {datos.get('plazo', 'No especificado')}
💰 PRESUPUESTO:          {datos.get('presupuesto', 'No especificado')}
🤝 CONTACTO PREFERIDO:   {conversation_state.opcion_contacto or 'No especificado'}

⚡ ACCIÓN REQUERIDA: Contactar en 24 horas vía
   {conversation_state.opcion_contacto or 'Método no especificado'}

═══════════════════════════════════════════════════════

📞 DATOS DE CONTACTO COMPLETOS
───────────────────────────────────────────────────────

Nombre:              {datos.get('contacto_nombre', 'No especificado')}
Correo:              {datos.get('contacto_email', 'No especificado')}
Teléfono:            {datos.get('contacto_telefono', 'No especificado')}

───────────────────────────────────────────────────────

💼 ESPECIFICACIONES DEL PROYECTO
───────────────────────────────────────────────────────

Tipo:                {datos.get('tipo_proyecto', 'No especificado')}
Descripción:         {datos.get('descripcion', 'No especificado')}
Plazo:               {datos.get('plazo', 'No especificado')}
Presupuesto:         {datos.get('presupuesto', 'No especificado')}

───────────────────────────────────────────────────────

💬 HISTORIAL COMPLETO DE LA CONVERSACIÓN
───────────────────────────────────────────────────────

"""
    
    for i, mensaje in enumerate(conversation_state.historial_mensajes, 1):
        usuario_icon = "👤" if mensaje['usuario'] == 'usuario' else "🤖"
        timestamp = datetime.fromisoformat(mensaje['timestamp']).strftime('%d/%m/%Y %H:%M')
        email_body += f"\n[{i}] {usuario_icon} {timestamp}\n"
        email_body += f"{mensaje['mensaje']}\n"
        email_body += "-" * 55 + "\n"
    
    email_body += f"""
───────────────────────────────────────────────────────

📊 INFORMACIÓN TÉCNICA
───────────────────────────────────────────────────────

Session ID:          {conversation_state.session_id}
Fecha de inicio:     {datetime.fromisoformat(conversation_state.fecha_inicio).strftime('%d/%m/%Y %H:%M')}
Fecha confirmación:  {datetime.fromisoformat(conversation_state.timestamp_confirmacion).strftime('%d/%m/%Y %H:%M') if conversation_state.timestamp_confirmacion else 'No confirmado'}

═══════════════════════════════════════════════════════

Mensaje automático del chatbot de Novahub SAS.
Responde a este correo para contactar al cliente.

"""
    return email_body

def cargar_conversacion(session_id):
    try:
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute('SELECT * FROM conversaciones WHERE session_id = ?', (session_id,))
        row = c.fetchone()
        conn.close()
        
        if not row:
            print(f"No se encontró conversación para session_id: {session_id}")
            return None
        
        state = ConversationState(session_id=row[0])
        state.estado = row[1]
        state.tipo_solicitud = row[2]
        state.fecha_inicio = row[3]
        state.datos_recolectados = json.loads(row[5]) if row[5] else {}
        state.opcion_contacto = row[6]
        state.historial_mensajes = json.loads(row[7]) if row[7] else []
        state.timestamp_confirmacion = row[9]
        state.campo_a_corregir = row[10]
        state.respuesta_pendiente = row[11]
        
        if row[8] and row[8] != 'N/A' and '/' in row[8]:
            try:
                state.pregunta_actual = int(row[8].split('/')[0])
            except ValueError:
                state.pregunta_actual = 0
                print(f"Error al parsear progreso_cotización: {row[8]}")
        
        print(f"Conversación cargada: {session_id}, estado: {state.estado}")
        return state
    except Exception as e:
        print(f"Error cargando conversación {session_id}: {e}")
        return None