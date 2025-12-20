# Use official lightweight Python image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (if any needed for Pillow/etc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for cache optimization
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose the port (Streamlit defaults to 8501)
EXPOSE 8080

# Environment variables (Defaults, override at runtime)
ENV PORT=8080

# Command to run the application
# We use 'sh' to allow binding to the $PORT variable required by Cloud Run
CMD streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
