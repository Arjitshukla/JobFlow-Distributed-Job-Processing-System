# Use a lightweight Python base image.
FROM python:3.12-slim

# Set the working directory inside the container.
WORKDIR /app

# Install dependencies first to improve Docker build caching.
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and database migration files.
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini .

# Expose the Processing Service port inside the container.
EXPOSE 8001

# Start the FastAPI application.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]