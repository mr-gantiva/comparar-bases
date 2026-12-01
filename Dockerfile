# Imagen oficial ligera de Python 3.11
FROM python:3.11-slim

# Creamos el usuario estándar que usa Hugging Face Spaces (UID 1000)
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"

WORKDIR /app

# Instalamos primero las dependencias para aprovechar la caché de Docker
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Copiamos el resto de la aplicación con permisos para el usuario
COPY --chown=user . .

# Hugging Face Spaces escucha siempre en el puerto 7860
EXPOSE 7860

CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:7860", "--timeout", "120"]
