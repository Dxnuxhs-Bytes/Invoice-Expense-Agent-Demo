# Invoice and Expense Processing Agent

An AI-assisted invoice processing platform designed to automate invoice data extraction, validation, vendor verification, risk analysis, and finance review through a human-in-the-loop workflow.

## Overview

The application combines deterministic validation, AI-assisted analysis, retrieval-augmented generation (RAG), and role-based review workflows. It provides a web interface for uploading and reviewing invoices, managing vendors, examining processing results, and handling escalations.

## Key Features

- PDF and image invoice uploads
- OCR and AI-assisted invoice data extraction
- Invoice field and arithmetic validation
- Vendor verification and duplicate detection
- RAG-based policy assistance
- Invoice risk analysis and audit intelligence
- Human-in-the-loop review and escalations
- JWT authentication and role-based access control
- Audit history and review traceability

## System Architecture

```text
React Frontend (TypeScript / Vite)
              |
              v
       FastAPI Backend
              |
     +--------+---------+
     |        |         |
     v        v         v
 PostgreSQL  MinIO    Ollama
                       |
                       v
                    ChromaDB
                 (Policy Vectors)

Invoice Upload
      |
      v
OCR and Data Extraction
      |
      v
Validation and Vendor Checks
      |
      v
Risk and Policy Analysis
      |
      v
Human Review and Escalation
      |
      v
Audit History
```

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy |
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Database | PostgreSQL |
| AI inference | Ollama, Qwen 2.5 |
| Embeddings | Nomic Embed Text |
| Vector database | ChromaDB |
| AI orchestration | LangChain, LangGraph |
| Document processing | PyMuPDF, Tesseract OCR |
| Object storage | MinIO |
| Authentication | JWT, role-based access control |
| Deployment | Docker, Docker Compose, Nginx |

## Invoice Processing Workflow

1. A user uploads an invoice through the frontend.
2. The backend receives and stores the document.
3. OCR and document-processing components extract invoice information.
4. The application validates extracted fields and invoice calculations.
5. Vendor and duplicate checks identify potential issues.
6. AI-assisted risk and policy analysis provide additional review context.
7. Invoices requiring attention are routed for human review.
8. Authorized finance users review invoices and handle escalations.
9. Processing and review activity is retained for auditability.

## Human Review and Access Control

| Role | Access |
|---|---|
| Admin | Administrative access and invoice review operations |
| Finance Reviewer | Finance review, comments, assignments, and escalation handling |
| Viewer | Read-only access to permitted information |

Write operations and escalation assignments are restricted according to role permissions.

## AI and Validation Approach

AI-generated results assist invoice analysis and finance review. They do not replace deterministic validation or authorized human decisions.

The application separates:
- Deterministic checks, such as arithmetic and field validation.
- AI-assisted analysis, such as risk indicators and policy context.
- Human decisions, such as finance review and escalation resolution.

## Project Structure

```text
Invoice-Expense-Agent/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── docs/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── package.json
├── docs/
├── docker-compose.yml
├── .gitignore
└── README.md
```

## Local Deployment

### Prerequisites

- Docker Desktop with Docker Compose
- Existing PostgreSQL service and the `invoice_agent` database
- Existing MinIO service, the `invoice-documents` bucket, and restricted application credentials
- Existing Ollama service with `qwen2.5:1.5b` and `nomic-embed-text` available
- Private backend configuration files: `backend/.env` and `backend/.env.docker`
- Tesseract OCR (included in the backend Docker image)

The root Docker Compose setup runs only the application backend and frontend. PostgreSQL, MinIO, and Ollama are supporting services that must already be running and accessible from Docker through `host.docker.internal`.

The private environment files are intentionally excluded from Git. Prepare them from your existing secure local configuration before starting the application. Do not copy credentials into the README or commit environment files.

### Start the application

Run from the project root:

```powershell
docker build -t invoice-agent-backend:phase15 .\backend
docker compose up -d --build
docker compose ps
```

### Application Endpoints

| Service | URL |
|---|---|
| Frontend | http://localhost:8080 |
| Backend health | http://localhost:8000/health |
| Backend API documentation | http://localhost:8000/docs |

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for deployment details.

## Running Tests

### Backend

From the backend directory:

```powershell
python -m pytest -q
```

### Frontend

From the frontend directory:

```powershell
npx tsc --noEmit
npm run build
```

The current project validation has passed: 7 backend tests, frontend TypeScript checks, and frontend production build checks.

## Security Considerations

The application includes:
- JWT-based authentication
- Role-based authorization
- Password hashing
- Login rate limiting
- Token invalidation following relevant account changes
- Environment-based configuration for sensitive settings

Before production deployment:
- Use strong, unique secrets and keep them outside source control.
- Configure HTTPS.
- Restrict database and object-storage access.
- Review CORS and allowed origins.
- Apply appropriate backup, monitoring, and access-control policies.

Never commit `.env` files, credentials, tokens, or other sensitive configuration.

## ERP Integration Readiness

The project documents readiness considerations for a future ERP integration. A live ERP connection has **not** been implemented. Integration is deferred until the required ERP access, API documentation, and credentials are available.

See [docs/ERP_INTEGRATION_READINESS.md](docs/ERP_INTEGRATION_READINESS.md).

## Project Documentation

- [Deployment Guide](docs/DEPLOYMENT.md)
- [ERP Integration Readiness](docs/ERP_INTEGRATION_READINESS.md)
- [Phase 12 Test Report](backend/docs/PHASE_12_TEST_REPORT.md)

## Project Status

- Core invoice-processing application implemented.
- Authentication and role-based access controls implemented.
- Human-in-the-loop escalation workflow implemented.
- Deployment preparation and ERP integration readiness documented.
- GitHub repository publishing is pending.

Production deployment and live ERP integration remain separate activities.

## License

No open-source license has currently been selected. Unless a license is added to this repository, all rights are reserved by the copyright holder.
