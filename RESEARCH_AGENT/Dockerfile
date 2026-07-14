# CPU-only image — no CUDA base needed since the LLM runs on Groq's
# servers and embeddings use a tiny CPU-friendly model.
FROM python:3.11-slim

WORKDIR /app

# System deps for trafilatura/lxml
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data/vectorstore data/raw data/processed logs

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
