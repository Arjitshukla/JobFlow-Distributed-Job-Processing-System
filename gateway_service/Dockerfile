# Use a lightweight Python base image.
FROM python:3.12-slim

# Set the working directory inside the container.
WORKDIR /app

# Install Gateway dependencies.
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy Gateway application code.
COPY app/ ./app/
# Copy Gateway test files.
COPY tests/ ./tests/


# Expose the Gateway API port.
EXPOSE 8000

# Start the FastAPI application.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]