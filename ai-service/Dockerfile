# Use the official Python 3.12 slim image.
FROM python:3.12-slim

# Set the working directory.
WORKDIR /app

# Create a non-root application user.
RUN groupadd --system appuser && \
    useradd --system --gid appuser appuser

# Copy dependency definitions.
COPY ai-service/requirements.txt ./requirements.txt

# Install Python dependencies.
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source and assign ownership.
COPY --chown=appuser:appuser ai-service/app ./app

# Run the application as a non-root user.
USER appuser

# Expose the FastAPI port.
EXPOSE 8000

# Start the FastAPI application.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
