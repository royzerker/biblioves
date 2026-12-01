# Imagen única: compila la interfaz React y la sirve junto con la API FastAPI.

# 1) Frontend: React + Vite + TypeScript + Tailwind → frontend/dist
FROM node:22-alpine AS frontend
WORKDIR /app/frontend
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# 2) Backend: Python + FastAPI + psycopg
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FRONTEND_DIST=/app/frontend/dist
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/biblioves ./biblioves
COPY --from=frontend /app/frontend/dist /app/frontend/dist
RUN useradd --create-home biblioves
USER biblioves
EXPOSE 8000
CMD ["uvicorn", "biblioves.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
