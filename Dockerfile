# Dockerfile для ядра и плагинов (в реальном продакшене лучше разделить)
FROM python:3.11-slim

WORKDIR /app

# Установка зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода
COPY . .

# Переменные окружения по умолчанию
ENV PYTHONUNBUFFERED=1

CMD ["python", "main.py"]
