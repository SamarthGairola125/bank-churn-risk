# Optional: container for the live-scoring API (e.g. Hugging Face Spaces / Render). Build from the repo root:
#   docker build -f api/Dockerfile -t churn-api .   &&   docker run -p 8000:8000 churn-api
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY api/ api/
COPY models/ models/
COPY data/ data/
COPY reports/results/ reports/results/
ENV CORS_ORIGINS="*"
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
