# Invoice-Expense-Agent — Deployment Guide

## Architecture

- Frontend: React, Vite, Nginx — http://localhost:8080
- Backend: FastAPI — http://localhost:8000
- API documentation: http://localhost:8000/docs
- Database: Existing PostgreSQL 18 — host.docker.internal:5432
- Object storage: Existing MinIO — host.docker.internal:9000
- Local AI: Existing Ollama — host.docker.internal:11434
- OCR: Tesseract inside the backend container

PostgreSQL, MinIO, and Ollama are existing external services. Docker Compose does not recreate them.

## Prerequisites

- Docker Desktop running.
- Existing PostgreSQL service and invoice_agent database.
- Existing MinIO container, invoice-documents bucket, and restricted application credentials.
- Ollama running with qwen2.5:1.5b and nomic-embed-text available.
- Private backend environment files: backend/.env and backend/.env.docker.

Never commit environment files, passwords, tokens, or other secrets to Git.

## Start the application

From the project root, run:

    docker build -t invoice-agent-backend:phase15 .\backend
    docker compose up -d --build

Check container status:

    docker compose ps

Both backend and frontend containers should report healthy. PostgreSQL, MinIO, and Ollama are external services and must be verified separately.

## Verify deployment

- Backend health: http://localhost:8000/health
- Frontend: http://localhost:8080
- Swagger API documentation: http://localhost:8000/docs

Protected API endpoints may return HTTP 401 when no authentication token is supplied.

## Useful Docker commands

View logs:

    docker compose logs --tail 100 backend
    docker compose logs --tail 100 frontend

Follow backend logs:

    docker compose logs -f backend

Restart:

    docker compose restart

Stop without removing containers:

    docker compose stop

Start stopped containers:

    docker compose start

Remove application containers and network:

    docker compose down

Do not use docker compose down -v unless intentionally deleting Compose-managed volumes.

## Persistent data

Compose-managed volumes:
- invoice-expense-agent_invoice_chroma_data
- invoice-expense-agent_invoice_uploads

PostgreSQL data remains in the existing Windows PostgreSQL installation.
MinIO data remains in its existing Docker volume.

Do not delete or recreate existing PostgreSQL or MinIO storage during deployment.

## Troubleshooting

Backend logs:

    docker compose logs --tail 150 backend

Frontend logs:

    docker compose logs --tail 150 frontend

Check PostgreSQL:

    Get-Service postgresql-x64-18

Check MinIO:

    docker ps -a --filter name=invoice-minio

Check Ollama models:

    ollama list

Rebuild frontend:

    docker compose build frontend
    docker compose up -d

Rebuild backend:

    docker build -t invoice-agent-backend:phase15 .\backend
    docker compose up -d

## Production security checklist

Before public deployment:
- Rotate any credentials that may have been exposed.
- Use strong, unique database and MinIO credentials.
- Configure HTTPS and a production domain.
- Restrict network and firewall access.
- Keep secrets outside source control.
- Configure PostgreSQL and MinIO backups.
- Review authentication, roles, permissions, and audit logging.
- Configure monitoring, log retention, and recovery procedures.

## Phase 15 deployment verification

Verified:
- Backend Docker image built successfully.
- Frontend Docker image built successfully.
- Backend and frontend containers passed health checks.
- Backend health endpoint returned HTTP 200.
- Frontend returned HTTP 200.
- Frontend API requests reached the backend successfully.
- Invoice and risk-scoring API requests returned HTTP 200.
- Existing PostgreSQL, MinIO, and Ollama services were available.

This guide documents the local Docker deployment. Additional infrastructure and security work is required before public production deployment.
