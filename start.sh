#!/bin/bash
gunicorn --bind 0.0.0.0:$PORT chatbot_web:app