# Invoice-Expense-Agent - Deployment Guide

## Architecture

- Frontend: React, Vite, Nginx - http://localhost:8080
- Backend: FastAPI - http://localhost:8000
- API documentation: http://localhost:8000/docs
- Database: Existing PostgreSQL 18 - host.docker.internal:5432
- Object storage: Existing MinIO - host.docker.internal:9000
- Local AI: Existing Ollama - host.docker.internal:11434
- OCR: Tesseract inside the backend container

PostgreSQL, MinIO, and Ollama are existing external services. The root Docker Compose configuration does not recreate them.

## Network exposure

The root Compose configuration binds the application services to localhost:

- Backend: 127.0.0.1:8000
- Frontend: 127.0.0.1:8080

These services are intended for local desktop access.

Important MinIO security note:

- The existing MinIO container publishes ports 9000 and 9001 on all host interfaces (0.0.0.0).
- Port 9000 provides the S3-compatible API; port 9001 provides the console.
- Actual reachability depends on host firewall and network configuration.
- Do not change MinIO port bindings without first verifying backend connectivity through host.docker.internal.
- Restrict access through appropriate firewall rules.

## Prerequisites

- Docker Desktop running.
- Existing PostgreSQL service and invoice_agent database.
- Existing MinIO container, invoice-documents bucket, and application credentials.
- Ollama running with qwen2.5:1.5b and nomic-embed-text available.
- Private backend environment files: backend/.env and backend/.env.docker.

Never commit environment files, passwords, tokens, or other secrets to Git.

## Start the application

From the project root, build the backend image:

    docker build -t invoice-agent-backend:phase15 .\backend

Then build and start the Compose-managed application services:

    docker compose up -d --build

Note: The backend uses the explicitly built invoice-agent-backend:phase15 image. The Compose build operation builds the frontend image.

Check container status:

    docker compose ps

The backend and frontend should report healthy. MinIO is an existing external container and is not managed by the root Compose configuration.

## Verify deployment

Application endpoints:

- Backend health: http://localhost:8000/health
- Backend database health: http://localhost:8000/health/database
- Frontend: http://localhost:8080
- Swagger API documentation: http://localhost:8000/docs
- MinIO API liveness: http://localhost:9000/minio/health/live
- MinIO console: http://localhost:9001/
- Ollama API: http://localhost:11434

Docker health checks are configured for the backend and frontend. The existing MinIO container does not have a Docker health check configured, so verify its API separately.

Protected API endpoints may return HTTP 401 when no authentication token is supplied. This is expected for endpoints requiring authentication.

## Logging

Backend and frontend use Docker's json-file logging driver with rotation:

- Maximum file size: 10 MB.
- Maximum files: 3 per container.

View logs:

    docker compose logs --tail 100 backend
    docker compose logs --tail 100 frontend

Follow backend logs:

    docker compose logs -f backend

## Useful Docker commands

Restart Compose-managed services:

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

Other persistent storage:

- PostgreSQL data remains in the existing Windows PostgreSQL installation.
- MinIO data remains in its existing Docker volume, backend_minio_data.

Do not delete, recreate, or overwrite existing PostgreSQL or MinIO storage during deployment.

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
    docker compose up -d frontend

Rebuild backend:

    docker build -t invoice-agent-backend:phase15 .\backend
    docker compose up -d backend

## Production security checklist

Before public deployment:

- Rotate credentials that may have been exposed.
- Complete MinIO application credential rotation after establishing authorized administrative access and a safe replacement procedure.
- Use strong, unique database and MinIO credentials.
- Configure HTTPS and a production domain.
- Restrict network and firewall access, including MinIO ports 9000 and 9001.
- Keep secrets outside source control.
- Configure and test PostgreSQL and MinIO backups.
- Review authentication, roles, permissions, and audit logging.
- Configure monitoring, log retention, and recovery procedures.
- Review container images, dependencies, and deployment configuration.

## Phase 15 deployment verification

Verified during local deployment preparation:

- Backend Docker image built successfully.
- Frontend Docker image built successfully.
- Backend and frontend containers passed Docker health checks.
- Backend health endpoint returned HTTP 200.
- Frontend returned HTTP 200.
- Frontend API proxy forwarded requests to the backend.
- An unauthenticated protected API request returned HTTP 401, confirming authentication enforcement.
- Existing PostgreSQL connectivity was verified.
- Existing MinIO API and console responded successfully.
- Existing Ollama service and required models were available.
- Persistent Chroma, upload, and MinIO storage volumes were preserved.
- Backend and frontend logging rotation was verified.
- Backend and frontend restart policies were verified.

MinIO does not currently have a Docker health check. Its existing all-interface port bindings remain an outstanding network-security consideration.

This guide documents the local Docker deployment. Additional infrastructure and security work is required before public production deployment.