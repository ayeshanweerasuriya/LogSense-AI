# LogSense AI – Development Guide

This document explains how to set up, run, test, and develop LogSense AI locally.

It covers the currently implemented components:

- Node.js Express backend
- PostgreSQL database
- Python FastAPI AI service
- Rule-based anomaly detection
- Incident correlation
- Sample log-producing application
- Docker Compose environment

Instructions for the frontend, LLM integration, Kubernetes, CI/CD, and other planned components will be added as they are implemented.

---

## 1. Prerequisites

Install the following tools before starting development.

| Tool | Purpose |
|---|---|
| Git | Source control and repository management |
| Docker Desktop | Containerization and container management |
| Docker Compose | Running multiple services |
| Node.js 22 | Backend and sample application runtime |
| npm | Node.js package management |
| Python 3.12 | AI service development |
| pip | Python package management |
| VS Code | Recommended development environment |
| WSL 2 with Ubuntu | Recommended Linux development environment |

Verify your installations:

```bash
git --version
node --version
npm --version
python3 --version
pip --version
docker --version
docker compose version
```

Docker Desktop must be running before executing Docker commands.

---

## 2. Clone the Repository

Clone the project from GitHub:

```bash
git clone git@github.com:ayeshanweerasuriya/LogSense-AI.git
```

Alternatively, use HTTPS:

```bash
git clone https://github.com/ayeshanweerasuriya/LogSense-AI.git
```

Navigate into the project:

```bash
cd LogSense-AI
```

Open the project in VS Code:

```bash
code .
```

---

## 3. Environment Configuration

The project uses environment variables to configure database credentials and application settings.

Create a local environment file from the example:

```bash
cp .env.example .env
```

Open `.env`:

```bash
code .env
```

Configure your local PostgreSQL password:

```env
POSTGRES_PASSWORD=your_strong_local_password
```

Replace the placeholder with a strong local password.

**Important:**

- Never commit `.env` to Git.
- Do not share database credentials publicly.
- The `.env.example` file contains placeholders and can safely be committed.
- Docker Compose reads the root `.env` file automatically.

### Initialize the development database schema

From the project root, execute:

```bash
docker exec -i logsense-postgres psql -U logsense_user -d logsense < backend/src/database/schema.sql
```

### Test Database Configuration

The backend integration tests use a separate database to avoid modifying development data.

Create a root-level `.env.test` file:

```bash
touch .env.test
```

Add:

```env
POSTGRES_DB=logsense_test
```

The test command loads `.env` first and `.env.test` second, allowing the test database name to override the development database name.

The `.env.test` file should remain untracked by Git.

---

## 4. Start the Application with Docker Compose

The current Docker Compose configuration manages four services:

| Service | Technology | Purpose |
|---|---|---|
| `postgres` | PostgreSQL 17 | Persistent log storage |
| `backend` | Node.js / Express | Log ingestion, validation and retrieval |
| `sample-app` | Node.js | Generates structured application logs |
| `ai-service` | Python / FastAPI | Log analysis, anomaly detection and incident correlation |

From the project root, build and start all services:

```bash
docker compose up -d --build
```

Check the container status:

```bash
docker compose ps
```

The PostgreSQL, backend, and AI service containers should eventually report healthy status. The sample application should report running.

### Verify Backend Health

```bash
curl http://localhost:3000/health
```

Check database connectivity through the backend:

```bash
curl http://localhost:3000/ready
```

### Verify AI Service Health

Check the AI service:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "logsense-ai"
}
```

Check readiness:

```bash
curl http://localhost:8000/ready
```

Expected response:

```json
{
  "status": "ready",
  "service": "logsense-ai"
}
```

### Access API Documentation

FastAPI automatically provides interactive API documentation.

Open:

```text
http://localhost:8000/docs
```

The OpenAPI specification is also available at:

```text
http://localhost:8000/openapi.json
```

### View Container Logs

Backend:

```bash
docker logs logsense-backend
```

PostgreSQL:

```bash
docker logs logsense-postgres
```

AI service:

```bash
docker logs logsense-ai-service
```

Sample application:

```bash
docker logs logsense-sample-app
```

Follow all service logs continuously:

```bash
docker compose logs -f
```

---

## 5. Backend Development

The backend is built using Node.js and Express.

### Backend Structure

```text
backend/
├── src/
│   ├── config/
│   │   └── database.js
│   ├── database/
│   │   └── schema.sql
│   ├── middleware/
│   │   └── error.middleware.js
│   ├── routes/
│   │   └── log.routes.js
│   ├── services/
│   │   └── log.service.js
│   ├── utils/
│   │   ├── api-response.js
│   │   └── log.validator.js
│   ├── app.js
│   └── server.js
├── tests/
│   ├── api.integration.test.js
│   └── log.validator.test.js
├── Dockerfile
└── package.json
```

### Install Dependencies

Navigate to the backend directory:

```bash
cd backend
```

Install dependencies:

```bash
npm ci
```

### Run the Backend Locally

Make sure PostgreSQL is running first:

```bash
docker compose up -d postgres
```

Start the backend development server:

```bash
npm run dev
```

The backend will be available at:

```text
http://localhost:3000
```

Nodemon automatically restarts the backend when source files change.

**Important:** When running the backend locally, do not start the Dockerized backend at the same time because both use port 3000.

You can stop the Dockerized backend while retaining PostgreSQL:

```bash
docker compose stop backend
```

Start it again when needed:

```bash
docker compose start backend
```

---

## 6. Database Management

LogSense AI uses PostgreSQL for persistent log storage.

### Database Configuration

The database is configured through environment variables.

| Variable | Default value |
|---|---|
| POSTGRES_HOST | localhost (local development) |
| POSTGRES_PORT | 5432 |
| POSTGRES_DB | logsense |
| POSTGRES_USER | logsense_user |
| POSTGRES_PASSWORD | Configured in `.env` |

Inside Docker Compose, the backend uses `postgres` as the database hostname.

### Database Schema

The database schema is maintained in:

```text
backend/src/database/schema.sql
```

The schema defines the `logs` table and indexes used for log retrieval and filtering.

PostgreSQL initializes the database when its persistent volume is first created.

### Access PostgreSQL

Connect to the development database:

```bash
docker exec -it logsense-postgres psql -U logsense_user -d logsense
```

List tables:

```sql
\dt
```

Inspect the logs table:

```sql
\d logs
```

Check the number of stored logs:

```sql
SELECT COUNT(*) FROM logs;
```

Exit PostgreSQL:

```sql
\q
```

### Create the Test Database

The test database must be created separately the first time the project is set up.

From the project root:

```bash
docker exec logsense-postgres psql -U logsense_user -d postgres -c "CREATE DATABASE logsense_test;"
```

Initialize its schema:

```bash
docker exec -i logsense-postgres psql -U logsense_user -d logsense_test < backend/src/database/schema.sql
```

The development and test databases are separate. Backend integration tests should use `logsense_test`.

---

## 7. Automated Testing

LogSense AI currently uses:

- Node.js built-in test runner for backend tests.
- Pytest for AI service tests.
- FastAPI TestClient for AI API endpoint tests.

### Backend Tests

The backend test files are:

| Test file | Purpose |
|---|---|
| `tests/log.validator.test.js` | Unit tests for log validation |
| `tests/api.integration.test.js` | Integration tests for API endpoints and database operations |

Run all backend tests from the backend directory:

```bash
cd backend
npm test
```

The test command loads `.env` and `.env.test` and runs the Node.js test runner.

The backend currently has 38 automated tests.

### AI Service Tests

The AI service uses Pytest.

Its test files are:

| Test file | Purpose |
|---|---|
| `tests/test_anomaly_detector.py` | Unit tests for anomaly detection |
| `tests/test_incident_correlator.py` | Unit tests for incident correlation |
| `tests/test_analysis.py` | API endpoint and request-validation tests |

### Set Up the Python Virtual Environment

From the project root:

```bash
cd ai-service
```

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

The development requirements include:

- Production dependencies from `requirements.txt`.
- Pytest for automated testing.
- `httpx2` for the FastAPI TestClient integration.

### Run AI Service Tests

Run all AI service tests:

```bash
python -m pytest tests/ -v
```

Run individual test modules:

```bash
python -m pytest tests/test_anomaly_detector.py -v
```

```bash
python -m pytest tests/test_incident_correlator.py -v
```

```bash
python -m pytest tests/test_analysis.py -v
```

### Current AI Service Test Coverage

The AI service currently has 15 automated tests.

| Area | Tests |
|---|---:|
| Analysis API | 5 |
| Anomaly detection | 5 |
| Incident correlation | 5 |
| **Total** | **15** |

The API tests cover:

- Successful log analysis.
- Empty batch rejection.
- Maximum batch size enforcement.
- Invalid log level rejection.
- Timestamp timezone validation.

### Test Database Isolation

Backend integration tests use the `logsense_test` database rather than the development database.

Before running backend tests, ensure:

1. Docker Desktop is running.
2. The PostgreSQL container is running.
3. The `logsense_test` database exists.
4. The test database has the required schema.
5. The root `.env.test` file is configured correctly.

AI service unit and API tests currently run independently of PostgreSQL.

---

## 8. Sample Application

The sample application generates structured e-commerce application logs.

Its source code is located in:

```text
sample-app/src/index.js
```

It simulates application events such as:

- User login
- Product views
- Order creation
- Payment processing
- Database connection failures
- API rate limiting
- Payment failures

### Start the Sample Application

Make sure the backend is running first.

Navigate to the sample application:

```bash
cd sample-app
```

Start it:

```bash
npm start
```

The application generates structured JSON logs and sends them to:

```text
http://localhost:3000/api/logs
```

Press `Ctrl+C` to stop the application.

The sample application currently uses Node.js built-in functionality and does not require additional npm dependencies.

### Run Through Docker Compose

The sample application is also managed by Docker Compose.

Start it with:

```bash
docker compose up -d sample-app
```

View its logs:

```bash
docker logs -f logsense-sample-app
```

Inside Docker Compose, the sample application sends logs to:

```text
http://backend:3000/api/logs
```

---

## 9. AI Service Development

The AI service is built using Python and FastAPI.

It is responsible for analyzing structured application logs, detecting suspicious patterns, and grouping related anomalies into incidents.

The AI service runs independently from the Node.js backend.

### AI Service Structure

```text
ai-service/
├── app/
│   ├── api/
│   │   └── routes/
│   │       ├── analysis.py
│   │       └── health.py
│   ├── models/
│   │   └── log.py
│   ├── services/
│   │   ├── log_analyzer.py
│   │   ├── anomaly_detector.py
│   │   └── incident_correlator.py
│   └── main.py
├── tests/
│   ├── test_analysis.py
│   ├── test_anomaly_detector.py
│   └── test_incident_correlator.py
├── requirements.txt
├── requirements-dev.txt
└── Dockerfile
```

### Dependencies

Production dependencies are maintained in:

```text
ai-service/requirements.txt
```

Current dependencies:

```text
fastapi>=0.115,<1.0
uvicorn[standard]>=0.30,<1.0
```

Development dependencies are maintained separately in:

```text
ai-service/requirements-dev.txt
```

This keeps testing packages out of the production Docker image.

### Log Analysis API

The AI service exposes the following analysis endpoint:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/analyze` | Analyze a batch of application logs |

The endpoint accepts a JSON request containing a `logs` array.

Example:

```json
{
  "logs": [
    {
      "timestamp": "2026-12-01T10:00:00Z",
      "level": "ERROR",
      "service": "ecommerce-api",
      "event": "PAYMENT_FAILED",
      "message": "Payment processing failed",
      "durationMs": 3500,
      "requestId": "req-001"
    }
  ]
}
```

### Request Validation

The AI service uses Pydantic models to validate incoming log entries.

Current validation includes:

- Required timestamp, level, service, event, and message fields.
- Supported severity levels: `INFO`, `WARN`, and `ERROR`.
- Timestamp timezone validation.
- Service and event length restrictions.
- Optional request ID, environment, duration, and status code validation.
- Optional error and metadata objects.
- Batch size between 1 and 500 logs.

Invalid requests return HTTP 422.

### Analysis Pipeline

The current analysis pipeline consists of three main stages.

**1. Log Analysis**

Implemented in:

```text
app/services/log_analyzer.py
```

The analyzer calculates:

- Total number of logs.
- Severity distribution.
- Logs grouped by service.
- Events grouped by event type.
- WARN and ERROR issues.

**2. Anomaly Detection**

Implemented in:

```text
app/services/anomaly_detector.py
```

The current rule-based detector identifies:

| Anomaly | Detection rule | Severity |
|---|---|---|
| ERROR_SPIKE | At least 3 errors for one service | HIGH |
| REPEATED_FAILURE | At least 3 identical error events for one service | HIGH |
| SLOW_REQUEST | Request duration exceeds 2000 ms | MEDIUM |
| DATABASE_CONNECTION_FAILURES | At least 2 ERROR events containing `DATABASE_CONNECTION_FAILED` | CRITICAL |

These thresholds are initial development values and may be adjusted as the detection system evolves.

Detection currently operates on the submitted batch rather than persistent time-window history.

**3. Incident Correlation**

Implemented in:

```text
app/services/incident_correlator.py
```

The incident correlator groups anomalies based on shared affected services.

It uses a Union-Find (Disjoint Set Union) approach to identify related anomalies, including transitive relationships.

Each generated incident includes:

- Incident ID.
- Highest severity among its anomalies.
- Affected services.
- Number of correlated anomalies.
- Associated anomaly details.

Incident IDs are currently generated within each analysis batch and are not persistent.

### Test the Analysis Endpoint

With the AI service running through Docker Compose, submit a request:

```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "logs": [
      {
        "timestamp": "2026-12-01T10:00:00Z",
        "level": "ERROR",
        "service": "ecommerce-api",
        "event": "PAYMENT_FAILED",
        "message": "Payment processing failed",
        "durationMs": 3500,
        "requestId": "req-001"
      }
    ]
  }'
```

The response contains:

- Overall log statistics.
- Detected issues.
- Anomalies.
- Anomaly count.
- Correlated incidents.
- Incident count.

### Rebuild the AI Service

After modifying AI service source code, rebuild and restart only the AI service:

```bash
docker compose up -d --build ai-service
```

Check its status:

```bash
docker compose ps ai-service
```

View its logs:

```bash
docker logs -f logsense-ai-service
```

**Important:** The AI service exposes port 8000. Avoid starting another local Uvicorn instance on the same port while the Dockerized service is running.

If local development requires running Uvicorn separately, stop the Dockerized AI service first:

```bash
docker compose stop ai-service
```

Then start the local server from `ai-service`:

```bash
uvicorn app.main:app --reload --port 8001
```

The local development server will be available at:

```text
http://localhost:8001
```

---

## 10. Docker Commands

Common commands used during development:

| Command | Purpose |
|---|---|
| `docker compose up -d` | Start services |
| `docker compose up -d --build` | Rebuild and start all services |
| `docker compose down` | Stop and remove containers and networks |
| `docker compose stop` | Stop services without removing containers |
| `docker compose start` | Start existing stopped containers |
| `docker compose ps` | Display service status |
| `docker compose logs -f` | Follow service logs |
| `docker compose restart backend` | Restart backend |
| `docker compose up -d --build ai-service` | Rebuild and restart AI service |
| `docker compose build backend` | Build backend image |
| `docker compose exec backend sh` | Open a shell inside the backend container |
| `docker volume ls` | List Docker volumes |

**Database persistence:** The PostgreSQL database uses the `logsense_postgres_data` Docker volume. Running `docker compose down` preserves this volume.

Avoid using:

```bash
docker compose down -v
```

unless you intentionally want to delete the database volume and its stored data.

---

## 11. Troubleshooting

### PostgreSQL Connection Refused

Check container status:

```bash
docker compose ps
```

Check PostgreSQL logs:

```bash
docker logs logsense-postgres
```

Verify PostgreSQL is accepting connections:

```bash
docker exec logsense-postgres pg_isready -U logsense_user -d logsense
```

### Backend Container Is Unhealthy

Check its logs:

```bash
docker logs logsense-backend
```

Verify the health endpoint:

```bash
curl http://localhost:3000/health
```

### AI Service Container Is Unhealthy

Check its logs:

```bash
docker logs logsense-ai-service
```

Verify the health endpoint:

```bash
curl http://localhost:8000/health
```

Check whether the service is listening on port 8000:

```bash
docker compose ps ai-service
```

If source changes have not appeared in the container, rebuild it:

```bash
docker compose up -d --build ai-service
```

### Port 3000 or 8000 Already in Use

Check whether the corresponding service is already running locally or inside Docker.

Avoid running both instances simultaneously on the same host port.

### Test Database Does Not Exist

Create the database and initialize its schema using the instructions in the Database Management section.

### Python Dependencies Are Missing

Activate the AI service virtual environment:

```bash
cd ai-service
source .venv/bin/activate
```

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

### Environment Variables Are Missing

Verify that:

- `.env` exists in the project root.
- `POSTGRES_PASSWORD` is configured.
- `.env.test` exists when running backend tests.
- `POSTGRES_DB=logsense_test` is configured in `.env.test`.

---

## 12. Development Workflow

The recommended development workflow is:

1. Pull the latest changes from GitHub.
2. Create a feature branch when working on a new feature.
3. Implement the changes.
4. Update `docs/DEVELOPMENT.md` when implementation details or development procedures change.
5. Run relevant automated tests.
6. Verify the application locally or through Docker Compose.
7. Review the Git changes.
8. Commit with a meaningful commit message.
9. Push changes to GitHub.

Example:

```bash
git pull origin main

git switch -c feature/your-feature-name

# Implement changes and run tests.

git status --short
git diff --check

git add <specific-files>
git commit -m "feat: describe your changes"

git push -u origin feature/your-feature-name
```

---

## 13. Future Development

The following areas are planned for future implementation:

- LLM-based incident diagnosis.
- Ollama integration for local LLM inference.
- External LLM API integration.
- Persistent incident history and advanced correlation.
- Redis integration.
- Next.js frontend.
- Kubernetes deployment.
- Jenkins CI/CD pipeline.
- Terraform infrastructure provisioning.
- AWS deployment.
- Prometheus and Grafana monitoring.

---

For an overview of the project, architecture, objectives, and technology stack, see the main [README](../README.md).
