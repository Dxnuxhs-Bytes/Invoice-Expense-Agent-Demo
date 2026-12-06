# Invoice and Expense Processing Agent

An AI-assisted invoice processing platform built with FastAPI, React, TypeScript, PostgreSQL, OCR, and local language models.

## Features
- Invoice PDF and image uploads
- OCR and AI-assisted data extraction
- Invoice validation and policy checks
- Vendor verification and duplicate detection
- Risk analysis and audit intelligence
- Human-in-the-loop review
- RAG-based policy assistance
- JWT authentication and role-based access control

## Technology
- Backend: Python, FastAPI, SQLAlchemy
- Database: PostgreSQL
- AI: Ollama, ChromaDB, LangChain, LangGraph
- OCR: PyMuPDF, Tesseract
- Storage: MinIO
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Infrastructure: Docker, Docker Compose, Nginx

## Documentation
- [Deployment Guide](docs/DEPLOYMENT.md)
- [ERP Integration Readiness](docs/ERP_INTEGRATION_READINESS.md)
- [Phase 12 Test Report](backend/docs/PHASE_12_TEST_REPORT.md)

## Run with Docker

    docker compose up -d --build
    docker compose ps

Frontend: http://localhost:8080
Backend health: http://localhost:8000/health
API documentation: http://localhost:8000/docs

PostgreSQL, MinIO, and Ollama are existing supporting services. See the deployment guide for prerequisites.

## Tests
Run backend tests from the backend directory: `python -m pytest -q`.
Run frontend checks from the frontend directory: `npx tsc --noEmit` and `npm run build`.

## Security
- Never commit credentials, secrets, or environment files.
- Use a strong JWT signing secret.
- Keep local database files and uploaded documents out of source control.

## Project Status
Deployment preparation is in progress. ERP integration is documented, but no live ERP system is connected.
