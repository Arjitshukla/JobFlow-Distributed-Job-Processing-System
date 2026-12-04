docker exec -it jobflow_postgres_fresh psql -U jobflow_user -d jobflow_db
uvicorn app.main:app --reload --port 8001
uvicorn app.main:app --reload --port 8000

## Docker
docker compose up -d redis
docker start jobflow_postgres_fresh



### Processing Service

uvicorn app.main:app --reload --port 8001



### Gateway Service

uvicorn app.main:app --reload --port 8000



### ARQ Worker

arq app.worker.WorkerSettings



###  Swagger

http://127.0.0.1:8000/docs