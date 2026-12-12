# Invoice Expense Agent — Public Demo Deployment Guide

## 1. Purpose and deployment status

This guide covers the public, synthetic-data-only demonstration application.

The objective is a free-tier, portfolio-friendly deployment using:
- Render Free Docker Web Service.
- One combined frontend and backend container.
- Nginx serving the React/Vite frontend.
- FastAPI serving the dedicated public demo API.
- A separate Neon PostgreSQL database containing synthetic data only.
- HTTPS through Render.
- Viewer-only authentication and read-only business-data access.

This is the approved target architecture, not confirmation of a completed deployment.

The existing local Invoice Expense Agent remains separate and must not be used as the public demo runtime.

The public demo must never use:
- The existing `invoice_agent` database.
- Local MinIO storage.
- Local Ollama services or models.
- Production application credentials.
- Real invoices, vendor information, or personal information.

A live ERP connection is not required.

## 2. Deployment architecture

### Target request flow

    Visitor
       |
       v
    Render HTTPS / public edge
       |
       v
    Nginx (public PORT)
       |
       +---- React/Vite static frontend
       |
       +---- Approved demo API routes
                    |
                    v
             FastAPI (127.0.0.1:8000)
                    |
                    v
             Neon PostgreSQL
             invoice_agent_demo

The intended Render deployment uses one public Docker web service.

Nginx serves the frontend and proxies only:
- `POST /api/v1/auth/demo-session`
- `/api/v1/demo/...`

Other `/api/` endpoints must return a JSON 404 response.

FastAPI must listen on loopback inside the combined container. It must not be independently exposed to the public internet.

The frontend must use same-origin API requests with:

    VITE_API_BASE_URL=/

The frontend and API therefore share the Render public hostname.

The combined-container Docker implementation, process supervision, Nginx configuration, and health checks still require implementation and verification.

### Render free-tier limitations

The free web service is suitable for a project showcase, not guaranteed always-on production availability.

Plan for:
- Automatic sleep after approximately 15 minutes without inbound traffic.
- A cold-start delay that can take around a minute.
- 512 MB service memory.
- Limited monthly free instance hours.
- Possible restarts and ephemeral runtime storage.

Do not rely on local container storage for persistent application data.

Do not upgrade to a paid Render plan without explicit approval.

Render free PostgreSQL databases have a limited lifetime. Use the separately approved Neon database for the demo instead.

Verify current provider quotas and plan restrictions before deployment because free-tier policies can change.

## 3. Required production environment variables

The current `backend/demo_app/config.py` requires seven variables for production.

| Variable | Requirement |
|---|---|
| `DEMO_MODE` | Must be `true` |
| `DEMO_DATABASE_URL` | Dedicated PostgreSQL connection URL |
| `DEMO_JWT_SECRET_KEY` | Unique random secret of at least 32 characters |
| `DEMO_USER_EMAIL` | Dedicated demo viewer email |
| `DEMO_FRONTEND_URL` | Public HTTPS origin of the combined Render service |
| `DEMO_DATABASE_ALLOWED_HOST` | Exact approved Neon database hostname |
| `DEMO_FRONTEND_ALLOWED_HOST` | Exact hostname used by `DEMO_FRONTEND_URL` |

Example structure only:

    DEMO_MODE=true
    DEMO_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@YOUR-NEON-HOST:5432/invoice_agent_demo
    DEMO_JWT_SECRET_KEY=REPLACE_WITH_A_UNIQUE_RANDOM_SECRET
    DEMO_USER_EMAIL=demo.viewer@example.com
    DEMO_FRONTEND_URL=https://your-demo-service.onrender.com
    DEMO_DATABASE_ALLOWED_HOST=your-project.region.aws.neon.tech
    DEMO_FRONTEND_ALLOWED_HOST=your-demo-service.onrender.com

These are placeholders, not production credentials.

### Configuration validation

The current configuration enforces:

- Explicit demo mode.
- PostgreSQL connection scheme.
- Database name exactly `invoice_agent_demo`.
- A non-empty database hostname.
- Exact match between the database hostname and `DEMO_DATABASE_ALLOWED_HOST`.
- Approved Neon hostnames ending in `.neon.tech`.
- Public HTTPS frontend origin.
- No frontend URL credentials, query string, fragment, or non-standard port.
- No localhost, local, internal, or IP-address frontend hostname.
- Exact match between the frontend hostname and `DEMO_FRONTEND_ALLOWED_HOST`.
- JWT secret length of at least 32 characters.

The application sets:
- `APP_ENV=production`
- `DEBUG=false`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15`

The application configuration sets these values before importing the existing application modules.

### Local configuration exception

The existing local Docker demo uses:

    DEMO_FRONTEND_URL=http://127.0.0.1:18088

That exact local origin requires:

    DEMO_DATABASE_URL host = host.docker.internal

This is a local-only exception. Do not use it for Render deployment.

The production environment must use the approved Neon hostname and public HTTPS Render hostname.

### Secret handling

- Enter production variables through Render's environment-variable settings.
- Never bake secrets into Docker images.
- Never commit private environment files.
- Never paste passwords, connection strings, JWT secrets, or tokens into project documentation.
- Do not use the local private environment file as a production configuration source.
- Keep `backend/.env.example` as a placeholder template.
- Preserve `DEMO_MODE=false` in the example template.

## 4. Database requirements

The public demo must use a separate Neon PostgreSQL database named:

    invoice_agent_demo

It must contain synthetic data only.

The local demo database and its existing runtime credentials are not a hosted Neon deployment.

Before using a hosted database:

1. Provision or identify a dedicated Neon project.
2. Verify the actual database hostname and database name.
3. Verify that the database is not the existing private application database.
4. Use a dedicated runtime database role.
5. Ensure the runtime role cannot create schema objects or modify business records.
6. Configure secure database connectivity and SSL.
7. Verify connection limits and compute quotas.
8. Review backup and recovery options.
9. Confirm the database is suitable for the free-tier workload.

The local runtime database role was previously verified to have:
- No superuser privilege.
- No database-creation privilege.
- No role-creation privilege.
- No public-schema CREATE privilege.
- No table INSERT, UPDATE, DELETE, or TRUNCATE privilege.

These are local database findings, not proof of the privileges of a future Neon role. Verify the hosted runtime role independently.

### Connection pooling

The current application uses SQLAlchemy with `pool_pre_ping=True`.

The existing local database connection is not a Neon connection and does not use a Neon pooled hostname.

When the hosted Neon database is prepared, evaluate its pooled connection endpoint and connection limits. Use a suitable Neon connection string and SSL configuration.

Do not expose connection details in command output or documentation.

### Database seeding

The seed script is:

    backend/demo_app/seed.py

Seeding is a separate, explicitly approved operation.

Its execution requires:

    --execute

and:

    DEMO_SEED_CONFIRM=SEED_DEMO_DATABASE

Do not run the seed operation automatically during application startup or deployment.

Before any hosted seed operation:

1. Verify the hosted database identity.
2. Verify the hostname and database name.
3. Verify the dedicated seed role.
4. Confirm the database contains no existing tables or unrelated data.
5. Confirm the backup and recovery approach.
6. Obtain explicit approval for the actual target database and seed operation.

The seed script's existing-table check is a limited safeguard. It does not independently prove database isolation or establish that every possible database object is safe to overwrite.

Never run the hosted seed command against the local `invoice_agent` database or an existing production database.

The synthetic dataset includes fictional vendors, INR invoices, invoice line items, risk examples, escalations, and comments.

Do not re-seed an already initialized database.

## 5. Combined Docker image requirements

The intended deployment combines frontend and backend into one Docker web service.

The current Dockerfiles are separate:
- `frontend/Dockerfile` builds and serves the frontend.
- `backend/Dockerfile.demo` builds and runs the FastAPI demo backend.

Neither Dockerfile alone implements the final combined service.

The combined Docker design must:

1. Build the frontend using Node and the existing npm lockfile.
2. Install the dedicated backend demo dependencies.
3. Copy only explicitly required frontend and demo backend files.
4. Install and configure Nginx.
5. Serve the frontend static build using Nginx.
6. Proxy approved demo API routes to FastAPI on `127.0.0.1:8000`.
7. Run the processes under an appropriately restricted user.
8. Use reliable process supervision.
9. Exit the container if either critical service fails.
10. Verify both frontend and backend health.
11. Avoid writing application data to persistent-looking local container paths.
12. Keep secrets outside the image.

### Build-context isolation

A combined build using the repository root must not rely on the existing nested `.dockerignore` files.

Use a dedicated root-level Dockerfile-specific ignore file or another verified restrictive build-context strategy.

Allow only the required frontend build inputs and explicitly approved backend demo files.

Exclude:
- `.git`
- `.venv`
- `node_modules`
- `dist`
- local `.env` files
- private secrets
- database files and volumes
- uploads
- Chroma data
- test invoice documents
- backups
- logs
- caches
- local Docker artifacts

Inspect the effective Docker build context before publishing an image.

Do not change or remove the existing local Docker Compose configuration as part of the combined deployment work.

### Runtime process and health checks

The intended process arrangement is:

- Nginx listens on the Render-provided `PORT`.
- FastAPI listens only on `127.0.0.1:8000`.
- Nginx forwards approved API routes to FastAPI.
- A process supervisor or equivalent reliable entrypoint monitors both processes.

A successful frontend response alone is not sufficient to prove backend health.

The combined health-check design must verify:
- Nginx is responsive.
- FastAPI `/health` responds successfully.
- The service is able to handle the expected application startup configuration.

The current separate Docker health checks do not satisfy this combined requirement by themselves.

## 6. Nginx and trusted visitor-IP forwarding

The demo session endpoint uses:

    request.client.host

for rate-limit identification.

The current Nginx configuration forwards:

    X-Real-IP
    X-Forwarded-For
    X-Forwarded-Proto

Its current `X-Forwarded-For` configuration appends to the incoming chain.

For the public deployment, this must be reviewed and changed to a trusted-edge design.

Requirements:

1. Obtain the visitor IP from the verified Render/Cloudflare edge-provided client-IP header.
2. Validate the platform's documented header behavior before relying on it.
3. Overwrite the forwarded-IP value sent from Nginx to FastAPI.
4. Do not blindly append arbitrary visitor-supplied forwarded-IP values.
5. Configure Uvicorn to trust only the local Nginx proxy.
6. Never configure Uvicorn to trust every source using `--forwarded-allow-ips=*`.
7. Verify the observed `request.client.host` using controlled tests before opening public access.

The current local Uvicorn defaults were verified:

    proxy_headers=True
    forwarded_allow_ips=127.0.0.1,::1

Preserve restrictive proxy trust. The combined container should trust only the actual local Nginx-to-FastAPI proxy connection.

Do not assume that a local test proves Render's production edge behavior.

## 7. Rate limiting and abuse controls

The current demo session rate limiter uses:
- Maximum requests: 10.
- Window: 300 seconds.
- Block period: 300 seconds.
- In-memory storage.
- Process-local thread lock.

The limiter is compatible with a single FastAPI worker for this small showcase, but:

- Counters reset when the process restarts.
- Counters are not shared between multiple workers.
- Counters are not shared between multiple replicas.
- An incorrectly forwarded visitor IP can cause visitors to share the same rate-limit bucket.

Verify the actual visitor-IP behavior in the hosted deployment.

Do not treat the in-memory limiter as a replacement for platform-level abuse protection.

If the deployment later needs multiple workers or replicas, implement a shared rate-limiting store and review the design before scaling.

## 8. Public API and frontend behavior

The public application is based on:

    backend/demo_app/main.py

Swagger, ReDoc, and OpenAPI documentation routes are disabled.

Expected public endpoints include:

| Method | Endpoint |
|---|---|
| POST | `/api/v1/auth/demo-session` |
| GET | `/api/v1/demo/summary` |
| GET | `/api/v1/demo/invoices` |
| GET | `/api/v1/demo/invoices/{reference}` |
| GET | `/api/v1/demo/invoices/{reference}/risk` |
| GET | `/api/v1/demo/vendors` |
| GET | `/api/v1/demo/escalations` |

Expected behavior:
- Demo authentication issues a viewer token.
- Business-data routes require valid viewer authentication.
- Unauthenticated requests are rejected.
- Unauthorized roles are rejected.
- No public write operations are exposed.
- Unapproved `/api/` routes return 404.
- All displayed business records use synthetic data.

### Same-origin frontend and CORS

The target frontend API base URL is:

    /

The public frontend and API use the same Render hostname.

The configured `DEMO_FRONTEND_URL` must match the actual public HTTPS origin.

The backend CORS policy must continue to:
- Allow only the configured frontend origin.
- Disable credential sharing.
- Permit only the required methods and headers.

Verify that no localhost development API URL is embedded in the production frontend build.

## 9. Render deployment procedure

Do not begin these operations until the implementation and deployment prerequisites have been reviewed and explicitly approved.

### A. Prepare the application

1. Review the approved combined Docker implementation.
2. Verify its Dockerfile-specific build-context allowlist.
3. Build the image locally without changing the existing demo database.
4. Run the combined container with safe test configuration.
5. Verify Nginx and FastAPI health.
6. Verify frontend navigation and same-origin API routing.
7. Run the relevant backend and frontend tests.
8. Verify that no private environment file or backup entered the image.

### B. Prepare Neon

1. Create or identify the approved dedicated Neon project.
2. Create or verify the `invoice_agent_demo` database.
3. Configure restricted seed and runtime roles.
4. Verify the hosted runtime permissions.
5. Configure secure connectivity.
6. Review connection pooling, compute limits, and backup availability.
7. Obtain explicit approval before seeding.

### C. Prepare Render

1. Select Render Free.
2. Create one Docker web service using the approved repository and Dockerfile.
3. Configure the correct build context.
4. Configure the Render-provided public port.
5. Add the seven production environment variables through Render's secure settings.
6. Configure the approved health-check path.
7. Verify the deployment configuration before launching a deployment.

Do not select paid private services or paid database features.

Do not create a second public backend service.

### D. Deployment and verification

1. Deploy only after explicit approval.
2. Verify the Render service becomes healthy.
3. Verify the public HTTPS frontend.
4. Verify demo authentication.
5. Verify protected demo API endpoints.
6. Verify the viewer-only role.
7. Verify unsupported API routes return 404.
8. Verify the visitor-IP rate limiter using controlled tests.
9. Verify that no real or private application data is exposed.
10. Record the approved release identifier and deployment date.

Do not expose the public demo until all security checks pass.

## 10. Production security checklist

### Infrastructure
- [ ] Render Free plan selected.
- [ ] One combined Docker web service.
- [ ] Dedicated Neon PostgreSQL database.
- [ ] No connection to the existing private application database.
- [ ] HTTPS verified.
- [ ] Correct Render port configuration.
- [ ] No public direct FastAPI listener.
- [ ] Both Nginx and FastAPI health verified.

### Build and runtime
- [ ] Restrictive root build-context allowlist.
- [ ] No `.env` files or secrets in the image.
- [ ] No private backups or local data in the image.
- [ ] Non-root runtime user.
- [ ] Reliable process supervision.
- [ ] Single FastAPI worker for the current in-memory rate limiter.
- [ ] Uvicorn trusts only the local Nginx proxy.

### Database
- [ ] Hosted database identity verified.
- [ ] Database name verified.
- [ ] Runtime role has read-only table privileges.
- [ ] Runtime role cannot create schema objects.
- [ ] Secure database connectivity verified.
- [ ] Backup and recovery approach reviewed.
- [ ] Hosted seed explicitly approved and completed.

### Application
- [ ] Demo viewer account verified.
- [ ] JWT secret stored securely.
- [ ] All seven production variables validated.
- [ ] CORS origin verified.
- [ ] Frontend uses same-origin API requests.
- [ ] Unauthenticated API access rejected.
- [ ] Viewer-only authorization verified.
- [ ] No public write endpoints.
- [ ] Unsupported API routes return 404.
- [ ] Rate limiting verified against real visitor IPs.
- [ ] Synthetic data only.

### Release approval
- [ ] Public deployment explicitly approved.
- [ ] Public URL verified.
- [ ] Logs reviewed for secrets.
- [ ] Cold-start behavior understood.
- [ ] Recovery and rollback procedure reviewed.

## 11. Rollback and recovery

Maintain a record of every approved release, including:
- Image tag or immutable image digest.
- Deployment configuration version.
- Deployment date and time.
- Relevant health-check results.

For an application rollback:

1. Restrict incoming traffic if the service is unsafe.
2. Identify the last known-good approved release.
3. Verify the image tag or digest.
4. Restore the previous approved application image and configuration.
5. Restart the service using the approved procedure.
6. Verify Nginx, FastAPI, authentication, and read-only API behavior.
7. Reopen public access only after verification.

For suspected credential exposure:
- Restrict access while investigating.
- Rotate affected credentials using provider secret-management settings.
- Review deployment and access logs.
- Invalidate affected sessions using the approved token-version or secret-rotation procedure.
- Never put replacement secrets in source code or documentation.

For database recovery:
1. Identify the affected database.
2. Review the available backup and recovery point.
3. Obtain explicit approval before restoring or overwriting data.
4. Follow the approved PostgreSQL restoration procedure.
5. Verify the restored synthetic dataset and application compatibility.
6. Reopen access only after verification.

Application rollback and database restoration are separate operations.

Do not restore or overwrite the database merely because an application image is rolled back.

## 12. Verified project status

The following local checks have previously been completed:

- Public demo application and route registration reviewed.
- Demo configuration validation reviewed.
- Demo route and authorization tests passed.
- Full backend test suite passed: 70 tests.
- Python compile check passed.
- Synthetic seed script statically reviewed.
- Seed safeguards reviewed without executing the seed operation.
- Dedicated demo backend image built successfully.
- Backend image runs as non-root user `appuser`.
- Backup files and Python cache files excluded from the backend image.
- Container startup and backend health check passed.
- Root endpoint returned the expected read-only synthetic response.
- Health endpoint returned HTTP 200.
- Temporary smoke-test container removed.
- Local runtime database role verified as read-only at table level.
- Local demo database confirmed as `invoice_agent_demo`.
- Local database size and public table count inspected.
- Local database connection confirmed not to be a Neon connection.
- Authentication and in-memory rate limiter reviewed.
- Existing Nginx configuration reviewed.
- Existing frontend and backend Dockerfiles reviewed.
- Existing Docker ignore files reviewed.
- Uvicorn proxy-header defaults inspected.

These are local findings. They do not establish production deployment readiness.

### Still outstanding

- Implement combined frontend/backend Docker image.
- Implement restrictive root build-context allowlist.
- Implement reliable process supervision.
- Implement combined health checks.
- Finalize and verify trusted visitor-IP forwarding.
- Build and test the combined image.
- Provision or verify hosted Neon database.
- Verify hosted runtime and seed roles.
- Approve and execute hosted synthetic-data seeding.
- Configure Render service.
- Deploy the public application.
- Verify production HTTPS, authentication, authorization, and API behavior.
- Verify hosted rate limiting and visitor-IP behavior.
- Verify production recovery and rollback readiness.

No hosted database has been created or seeded as part of the previously completed local checks.

No public deployment has been completed.

This document is a deployment preparation guide, not proof of a production deployment.

---

## 13. Change control and permissions

The following operations require explicit user approval:

- Editing application source or Docker configuration.
- Changing local Docker Compose resources.
- Modifying or reseeding any database.
- Creating or changing hosted database resources.
- Creating or configuring Render services.
- Deploying or exposing the public demo.
- Staging, committing, or pushing Git changes.

Documentation changes do not authorize deployment or GitHub publishing.

The existing local Invoice Expense Agent must remain protected throughout the public demo deployment process.
