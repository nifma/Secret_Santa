FROM python:3.12-slim

# чтобы не писались .pyc и логи сразу в stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# системные зависимости (ssl, mysql client)
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# зависимости Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# код
COPY . .

# запуск
CMD ["python", "bot.py"]
