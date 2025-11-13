# 🤖 Chatbot Novahub SAS

Asistente virtual inteligente para Novahub SAS, desarrollado con Flask y JavaScript.

## ✨ Características

- 💬 Chat flotante interactivo
- 📱 Diseño responsive
- 🚀 Respuestas en tiempo real
- 🎨 Interfaz moderna y atractiva
- 📍 Sugerencias predefinidas

## 🚀 Despliegue

### Render (Recomendado)
1. Conecta tu repositorio de GitHub
2. Configura el build command: `pip install -r requirements.txt`
3. Configura el start command: `gunicorn --bind 0.0.0.0:$PORT chatbot_web:app`

### Local
```bash
pip install -r requirements.txt
python chatbot_web.py
```

## 🛠️ Tecnologías

- **Backend:** Flask (Python)
- **Frontend:** HTML5, CSS3, JavaScript
- **Despliegue:** Render
- **Servidor:** Gunicorn

## 📁 Estructura del Proyecto

```
chatbot-novahub/
├── chatbot_web.py          # Aplicación principal Flask
├── logica_chatbot.py     # Lógica del chatbot
├── requirements.txt      # Dependencias
├── templates/
│   └── index.html       # Plantilla HTML
├── static/
│   ├── css/            # Estilos CSS
│   └── js/             # Scripts JavaScript
└── README.md           # Documentación
```

## 🔧 Configuración

1. Clona el repositorio
2. Instala las dependencias: `pip install -r requirements.txt`
3. Ejecuta la aplicación: `python chatbot_web.py`
4. Abre `http://localhost:5000` en tu navegador

## 📝 Personalización

- Modifica `logica_chatbot.py` para personalizar las respuestas
- Actualiza los estilos en `static/css/`
- Personaliza el JavaScript en `static/js/chatbot.js`

## 📞 Contacto

**Novahub SAS**
- 🌐 Sitio web: [En desarrollo]
- 💬 Chat: Disponible en el sitio web

## 📄 Licencia

© 2024 Novahub SAS. Todos los derechos reservados.