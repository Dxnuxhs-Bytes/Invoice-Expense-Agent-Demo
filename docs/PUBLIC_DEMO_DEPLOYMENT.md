# Invoice Expense Agent — Public Demo Deployment Guide

## 1. Purpose and architecture

This guide covers the separate, synthetic-data-only public demo application.

The public demo consists of:

- Frontend: separately hosted React/Vite application.
- Backend: dedicated FastAPI application using `demo_app.main:app`.
- Database: dedicated PostgreSQL database containing synthetic data only.
- Authentication: fixed demo viewer account with short-lived JWT sessions.
- API access: read-only business-data endpoints.
- Transport: HTTPS through the hosting platform or reverse proxy.

The public demo is separate from the existing local Invoice Expense Agent deployment.

It must never use the existing `invoice_agent` database, local MinIO storage, local Ollama installation, or production application credentials.

The demo does not require a live ERP connection.

## 2. Important deployment restrictions

Before public deployment:

- Select and approve a hosting provider.
- Provision a dedicated PostgreSQL database for synthetic demo data.
- Confirm that the database is not shared with the existing application.
- Create a dedicated demo viewer account through the reviewed seed process.
- Configure HTTPS and the approved frontend domain.
- Generate a unique JWT secret for this environment.
- Review database access restrictions, backups, monitoring, and recovery.
- Confirm that no real invoices, vendor records, credentials, or personal information are present.

Do not execute the seed script or deploy the application until the target environment and database have been explicitly approved.

## 3. Backend environment configuration

The configuration template is:

    backend/.env.example

Create a separate private environment file:

    backend/.env.demo

Required variables:

| Variable | Requirement |
|---|---|
| DEMO_MODE | Must be true |
| DEMO_DATABASE_URL | Dedicated PostgreSQL connection URL |
| DEMO_JWT_SECRET_KEY | Unique random secret, at least 32 characters |
| DEMO_USER_EMAIL | Dedicated demo viewer email |
| DEMO_FRONTEND_URL | Approved HTTPS frontend origin |

Example structure only:

    DEMO_MODE=true
    DEMO_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
    DEMO_JWT_SECRET_KEY=REPLACE_WITH_A_UNIQUE_RANDOM_SECRET
    DEMO_USER_EMAIL=demo.viewer@example.com
    DEMO_FRONTEND_URL=https://your-approved-demo-domain.example

Do not copy these placeholders as production credentials.

Important configuration rules:

- The database URL must use PostgreSQL.
- Local database hosts are rejected by the demo configuration.
- The frontend origin must use HTTPS.
- The JWT secret must contain at least 32 characters.
- The application sets its environment to production and disables debug mode.
- Demo access tokens expire after 15 minutes.
- Never place real credentials in source code or commit environment files.

### Rate-limiter deployment considerations

The current demo session rate limiter allows up to 10 requests per IP address within a five-minute window. After the limit is reached, that IP address is blocked for five minutes.

The limiter uses in-memory storage and is protected by a process-local thread lock.

Consequently:

- Request counters reset when the backend process restarts.
- Counters are not shared between multiple backend workers or replicas.
- The current single-worker Docker configuration is consistent with this implementation.
- If the deployment later uses multiple workers or replicas, replace or supplement the in-memory limiter with a shared rate-limiting store before relying on it as a deployment-wide control.

Do not treat the in-memory limiter as a substitute for hosting-platform network protections or broader abuse monitoring.

Keep `.env.demo` private and verify that Git ignores it before using it.

## 4. Build the dedicated backend image

From the backend directory:

    docker build -f Dockerfile.demo -t invoice-agent-demo:local .

The dedicated Dockerfile:

- Uses Python 3.14 slim.
- Installs only the demo dependency set.
- Copies only the required application modules.
- Runs as non-root user `appuser`.
- Exposes port 8000.
- Includes a health check against `/health`.
- Starts `demo_app.main:app`.
- Does not copy local environment files, tests, backups, or generated Python cache files.

For a production registry, use an approved registry and a unique release tag rather than relying on the local `:local` tag.

## 5. Dedicated database preparation

The public demo requires a separately provisioned PostgreSQL database.

Before seeding:

1. Independently verify the database server hostname and database name.
2. Verify that the target database is dedicated exclusively to synthetic demo data.
3. Confirm that the target is not the existing private `invoice_agent` database or any production application database.
4. Verify the database identity and connection details used by the actual demo runtime.
5. Create restricted, unique database credentials for the demo.
6. Configure network access from the selected hosting environment.
7. Inspect the target database and ensure its default schema contains no tables.
8. Verify the database backup and recovery procedure before proceeding.

Do not rely on an empty-schema check alone to establish database isolation or confirm the target database identity.

Do not point `DEMO_DATABASE_URL` at the existing local or production application database.

The seed script refuses to proceed when it finds existing tables in the target default schema.

This is a limited table-existence safeguard. It does not independently prove that the database is dedicated to the demo, inspect every possible database object, or guarantee that the target contains no unrelated data.

## 6. Synthetic data seeding

The seed script is:

    demo_app/seed.py

Its default behavior is a dry run.

From the backend directory, the dry-run command is:

    docker run --rm --env-file .env.demo --entrypoint python invoice-agent-demo:local -m demo_app.seed

The dry run does not connect to the database or modify data.

Actual execution requires both:

    --execute

and:

    DEMO_SEED_CONFIRM=SEED_DEMO_DATABASE

The execution command is intentionally documented here but must not be run until the dedicated target database has been reviewed and explicitly approved:

    docker run --rm --env-file .env.demo -e DEMO_SEED_CONFIRM=SEED_DEMO_DATABASE --entrypoint python invoice-agent-demo:local -m demo_app.seed --execute

Seeding creates the synthetic demo records and the dedicated viewer account.

The reviewed dataset includes fictional vendors, INR invoices, line items, validation examples, escalations, and comments.

It intentionally contains demonstration cases such as duplicate invoice references, unusually high invoice values, validation failures, and rejected invoices.

Do not run the seed operation repeatedly. The existing-table guard is designed to reject a previously initialized database.

Take an appropriate database backup before any approved seed operation.

## 7. Backend runtime configuration

Configure the hosting platform with the five required `DEMO_*` environment variables.

Do not bake secrets into the Docker image.

The application listens on port 8000.

For a local-only runtime verification, use a loopback binding:

    docker run -d --name invoice-agent-demo --restart unless-stopped --env-file .env.demo -p 127.0.0.1:18000:8000 invoice-agent-demo:local

For a hosted environment, configure the platform's container port and networking according to its deployment instructions. Do not expose an unprotected backend port directly to the public internet.

Place the backend behind an HTTPS-enabled reverse proxy or approved hosting ingress.

The final public URL, domain, networking, and deployment settings depend on the hosting provider selected.

## 8. API verification

The following endpoints can be checked without database-backed authentication:

    GET /

Expected response identifies the application as a successful, read-only synthetic demo.

    GET /health

Expected response:

    {
        "status": "healthy",
        "application": "Invoice Expense Agent Public Demo"
    }

After the dedicated database has been approved and seeded, verify the demo session and protected API routes.

Business-data endpoints require a valid demo viewer token.

Expected public routes include:

| Method | Endpoint |
|---|---|
| POST | /api/v1/auth/demo-session |
| GET | /api/v1/demo/summary |
| GET | /api/v1/demo/invoices |
| GET | /api/v1/demo/invoices/{reference} |
| GET | /api/v1/demo/invoices/{reference}/risk |
| GET | /api/v1/demo/vendors |
| GET | /api/v1/demo/escalations |

The public demo disables Swagger, ReDoc, and OpenAPI endpoints.

Verify that unauthenticated business-data requests are rejected and that public business-data routes do not permit write operations.

## 9. Frontend and CORS

Configure the frontend to use the deployed demo backend URL.

Set:

    DEMO_FRONTEND_URL=https://your-approved-demo-domain.example

The backend CORS configuration permits the configured HTTPS frontend origin and does not enable credential sharing.

Verify:

- The frontend uses HTTPS.
- API requests reach the correct demo backend.
- Browser CORS checks succeed for the approved origin.
- Unapproved origins are rejected.
- No local development API URLs remain in the production frontend build.

Do not reuse the existing local application's frontend configuration without reviewing it for the public demo.

## 10. Production security checklist

Before opening the demo to the public:

- [ ] Dedicated synthetic-only PostgreSQL database approved.
- [ ] Database credentials restricted and unique.
- [ ] JWT secret generated and stored securely.
- [ ] Dedicated viewer account verified.
- [ ] HTTPS configured for frontend and backend.
- [ ] Approved CORS origin verified.
- [ ] Backend container runs as non-root.
- [ ] Container health checks pass.
- [ ] Authentication and authorization tests pass.
- [ ] Public endpoints return only approved synthetic fields.
- [ ] No public business-data write routes exist.
- [ ] Rate limiting verified.
- [ ] Database backups and restoration tested.
- [ ] Logs and monitoring configured.
- [ ] Secrets excluded from source control.
- [ ] Public deployment reviewed and explicitly approved.

## 11. Rollback and recovery

Maintain a record of every approved release, including its image tag or immutable image digest, deployment configuration version, and deployment time.

For an application rollback:

1. Stop or restrict incoming public traffic to the affected demo.
2. Identify the last known-good, previously approved backend and frontend releases.
3. Verify the selected image tags or immutable digests before deployment.
4. Restore the approved application images and their corresponding configuration.
5. Restart the affected services using the approved deployment procedure.
6. Verify backend health, frontend integration, authentication, and read-only API behavior.
7. Reopen public traffic only after the rollback has passed verification.

For suspected credential exposure or unauthorized access:

- Restrict public access while investigating.
- Rotate affected database credentials and JWT secrets through the hosting provider's secret-management facilities.
- Review access logs and deployment records.
- Invalidate affected sessions by using the approved token-version or credential-rotation procedure.
- Do not place replacement secrets in source code, logs, or deployment documentation.

For database recovery:

- First identify the affected database and determine whether restoration is necessary.
- Verify the availability, integrity, and recovery point of the approved PostgreSQL backup.
- Obtain explicit approval before restoring or overwriting database contents.
- Follow the approved PostgreSQL restoration procedure.
- Verify the restored synthetic dataset and application compatibility before reopening access.
- Do not assume that reverting a container restores database contents.
- Do not delete database volumes, backups, or storage as part of an application rollback.

Retain deployment logs, image identifiers, configuration version records, backup references, and recovery test results.

Application rollback and database restoration are separate operations. A database must never be restored or overwritten merely because an application image is being rolled back.

## 12. Current project verification status

Verified locally:

- Public demo application and route registration reviewed.
- Public demo configuration validation reviewed.
- Demo route and authorization tests passed.
- Full backend test suite passed: 70 tests.
- Python compile check passed.
- Synthetic seed script statically reviewed.
- Seed safeguards reviewed without executing the seed operation.
- Dedicated Docker image built successfully.
- Docker image runs as non-root user `appuser`.
- Backup files and Python cache files excluded from the image.
- Container startup and Docker health check passed.
- Root endpoint returned the expected read-only synthetic response.
- Health endpoint returned HTTP 200.
- Temporary smoke-test container removed.

Not yet performed:

- Hosted PostgreSQL provisioning.
- Hosted database seeding.
- Public frontend hosting.
- Public backend deployment.
- Production HTTPS and domain configuration.
- External production monitoring and recovery verification.

No hosted database has been created, no seed operation has been executed, and no public deployment has been performed.

This document is a deployment preparation guide, not confirmation that the public demo is production-deployed.
