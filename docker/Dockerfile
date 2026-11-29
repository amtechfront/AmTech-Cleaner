# Dockerfile - AmTech Cleaner v2.0.0
# Build multi-stage para otimizar tamanho da imagem

# ===== Stage 1: Build =====
FROM python:3.14-slim AS builder

WORKDIR /app

# Instala dependências de build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ===== Stage 2: Runtime =====
FROM python:3.14-slim AS runtime

WORKDIR /app

# Cria usuário não-root para segurança
RUN groupadd -r amtech && useradd -r -g amtech -s /bin/false amtech

# Instala apenas dependências de runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copia dependências instaladas do builder
COPY --from=builder /usr/local/lib/python3.14/site-packages /usr/local/lib/python3.14/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copia código da aplicação
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini ./
COPY pyproject.toml ./ 2>/dev/null || true

# Muda para usuário não-root
USER amtech

# Expõe a porta da aplicação
EXPOSE 8000

# Comando de inicialização
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
