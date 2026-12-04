# JobFlow – Distributed Job Processing System

A microservices-based job processing system built with **FastAPI, PostgreSQL, Redis, and ARQ**. The system separates public API handling from background job processing using two independent services.

## 1. Project Overview

JobFlow follows a microservices architecture with two main services:

1. **Gateway Service** – Handles public API requests, JWT authentication, request tracking, and communication with the Processing Service.
2. **Processing Service** – Handles internal job requests, persists jobs in PostgreSQL, queues background tasks in Redis, and processes them using an ARQ worker.

The Gateway Service does not directly access the Processing Service database.

## 2. Architecture

```text
                 Client
                   |
                   |
                   v
          Gateway Service
             FastAPI
             Port 8000
                   |
          JWT Authentication
          Request Tracking
                   |
          Async HTTPX Client
                   |
          Internal Service Auth
                   |
                   v
          Processing Service
             FastAPI
             Port 8001
                   |
             PostgreSQL
             Job Records
                   |
                   v
                Redis
              Job Queue
                   |
                   v
              ARQ Worker
                   |
                   v
          Update Job Status
              PostgreSQL
```

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| Pydantic | Request validation |
| SQLAlchemy | Database ORM |
| PostgreSQL | Persistent job storage |
| Alembic | Database migrations |
| Redis | Background job queue |
| ARQ | Asynchronous job processing |
| HTTPX | Async service-to-service communication |
| JWT | User authentication |
| Docker | Running infrastructure services |

## 4. Project Structure

```text
JobFlow/
│
├── gateway_service/
│   ├── .env
│   ├── .env.example
│   └── app/
│       ├── main.py
│       ├── api/
│       │   ├── routes.py
│       │   └── auth.py
│       ├── core/
│       │   ├── config.py
│       │   ├── security.py
│       │   └── errors.py
│       ├── services/
│       │   ├── processing_client.py
│       │   └── auth_service.py
│       ├── schemas/
│       │   ├── job.py
│       │   └── auth.py
│       ├── dependencies/
│       │   └── auth.py
│       ├── data/
│       │   └── store.py
│       └── middleware/
│           └── request_tracking.py
│
├── processing_service/
│   ├── .env
│   ├── .env.example
│   ├── alembic.ini
│   ├── migrations/
│   │   ├── env.py
│   │   └── versions/
│   └── app/
│       ├── main.py
│       ├── api/
│       │   └── routes.py
│       ├── core/
│       │   ├── config.py
│       │   └── logging_config.py
│       ├── dependencies/
│       │   └── auth.py
│       ├── db/
│       │   ├── base.py
│       │   └── database.py
│       ├── models/
│       │   └── job.py
│       ├── schemas/
│       │   └── job.py
│       └── worker.py
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 5. Prerequisites

Install the following before running the project:

- Python 3.11+
- Docker Desktop
- Git
- pip

## 6. Environment Configuration

Both services require their own environment configuration.

### Gateway Service

Create a `.env` file inside `gateway_service/` using `.env.example` as a reference.

```env
PROCESSING_SERVICE_URL=http://127.0.0.1:8001
PROCESSING_SERVICE_TIMEOUT=5.0

JWT_SECRET_KEY=change_me
INTERNAL_SERVICE_SECRET=change_me
```

### Processing Service

Create a `.env` file inside `processing_service/` using `.env.example` as a reference.

```env
INTERNAL_SERVICE_SECRET=change_me

DATABASE_URL=postgresql+asyncpg://jobflow_user:jobflow_password@localhost:5433/jobflow_db

REDIS_URL=redis://localhost:6379
```

**Important:**
- Use the same `INTERNAL_SERVICE_SECRET` in both services.
- Replace placeholder secrets with your own secure values.
- Never commit actual `.env` files or real secrets.
- Only `.env.example` files should be committed.

## 7. Start PostgreSQL and Redis

Open a terminal in the project root:

```powershell
docker compose up -d postgres redis
```

Check running containers:

```powershell
docker ps
```

Expected infrastructure:

| Service | Host Port |
|---|---|
| PostgreSQL | 5433 |
| Redis | 6379 |

The database configuration used by this project is:

- Database: `jobflow_db`
- Username: `jobflow_user`
- Password: `jobflow_password`

These are development credentials. Change them before using the project in a shared or production environment.

## 8. Install Python Dependencies

Create and activate a virtual environment from the project root:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

Install the dependencies required by the services:

```powershell
pip install fastapi uvicorn httpx pydantic-settings sqlalchemy asyncpg alembic arq python-jose passlib[bcrypt]
```

If additional dependencies are used by the schemas or authentication implementation, install those as well.

For a reproducible setup, maintain a `requirements.txt` containing the project's actual dependencies.

## 9. Run Database Migrations

Open a terminal and navigate to the Processing Service:

```powershell
cd processing_service
```

Run:

```powershell
alembic upgrade head
```

This creates the database tables defined by the migration history.

The current implementation includes the `jobs` table.

## 10. Run the Processing Service

Open a terminal:

```powershell
cd processing_service
```

Activate the virtual environment if it is not already active:

```powershell
..\.venv\Scripts\Activate.ps1
```

Start the API:

```powershell
uvicorn app.main:app --reload --port 8001
```

Processing Service Swagger documentation:

http://127.0.0.1:8001/docs

## 11. Run the ARQ Worker

Open another terminal:

```powershell
cd processing_service
```

Activate the virtual environment:

```powershell
..\.venv\Scripts\Activate.ps1
```

Start the worker:

```powershell
arq app.worker.WorkerSettings
```

The worker listens for jobs queued in Redis and processes them asynchronously.

The current worker simulates a background task and updates the job status in PostgreSQL.

## 12. Run the Gateway Service

Open another terminal:

```powershell
cd gateway_service
```

Activate the virtual environment:

```powershell
..\.venv\Scripts\Activate.ps1
```

Start the Gateway:

```powershell
uvicorn app.main:app --reload --port 8000
```

Gateway Swagger documentation:

http://127.0.0.1:8000/docs

## 13. Available APIs

### Gateway Service – Public APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/jobs` | Submit a new job |
| GET | `/api/v1/jobs/{job_id}` | Retrieve job details |
| GET | `/health` | Health check |
| GET | `/ready` | Readiness check |

### Processing Service – Internal APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/internal/v1/jobs` | Create and enqueue a job |
| GET | `/internal/v1/jobs/{job_id}` | Retrieve job details |
| GET | `/health` | Health check |
| GET | `/ready` | Readiness check |

Processing Service endpoints require the internal service authentication header. They are intended for service-to-service communication, not anonymous public requests.

## 14. Authentication and Service-to-Service Security

### User Authentication

The Gateway uses JWT authentication.

A valid access token must be provided when calling protected public APIs.

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

### Internal Service Authentication

The Gateway sends a shared internal service secret when communicating with the Processing Service.

```http
X-Internal-Secret: YOUR_INTERNAL_SERVICE_SECRET
```

The Processing Service validates this header before accepting internal requests.

## 15. Job Processing Workflow

1. Client sends a job creation request to the Gateway.
2. Gateway validates the request using Pydantic.
3. Gateway authenticates the user using JWT.
4. Gateway generates or propagates request tracking IDs.
5. Gateway sends an asynchronous HTTP request to the Processing Service.
6. Processing Service validates internal service credentials.
7. Processing Service saves the job in PostgreSQL.
8. The job is marked as `QUEUED`.
9. Processing Service enqueues the job in Redis.
10. ARQ Worker receives the queued job.
11. Worker updates the status to `PROCESSING`.
12. After successful execution, the status becomes `COMPLETED`.
13. If processing fails, the worker marks the job as `FAILED`.

## 16. Job Statuses

| Status | Meaning |
|---|---|
| CREATED | Job record created |
| QUEUED | Job added to the Redis queue |
| PROCESSING | Worker is processing the job |
| COMPLETED | Job processed successfully |
| FAILED | Job processing failed |

## 17. Request Tracking and Error Handling

The Gateway supports:

- `X-Correlation-ID` propagation.
- `X-Request-ID` propagation.
- Asynchronous HTTPX communication.
- Configurable downstream request timeout.
- Standardized downstream error mapping.

The Processing Service uses application logging for job creation, job retrieval, and worker execution.

## 18. Health and Readiness Checks

Gateway:

- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/ready

Processing:

- http://127.0.0.1:8001/health
- http://127.0.0.1:8001/ready

These endpoints help verify the availability of the services.



## Author

JobFlow – Distributed Job Processing System

Built using Python, FastAPI, PostgreSQL, Redis, and ARQ.