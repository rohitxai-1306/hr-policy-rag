# Container image for the HR Policy Assistant (the Streamlit chat app).
#
#   docker build -t hr-policy-app .
#   docker run --env-file .env -p 8501:8501 hr-policy-app
#
# Keys are never built into the image: they are passed in when the container runs.

# Same Python version as the project (.python-version).
FROM python:3.12-slim

# All following commands run inside /app.
WORKDIR /app

# uv installs the libraries much faster than pip. Copy it from its official image.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install the libraries first, on their own. Docker keeps this step cached,
# so changing the code later does not install everything again.
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Download the keyword search model (BM25) now, while building,
# so the app does not have to download it when it starts.
ENV FASTEMBED_CACHE_PATH=/app/.fastembed
RUN python -c "from fastembed import SparseTextEmbedding; SparseTextEmbedding(model_name='Qdrant/bm25')"

# Copy the project. data/ is only needed to run ingestion from this image.
COPY .streamlit/ ./.streamlit/
COPY src/ ./src/
COPY data/ ./data/

# Run as a normal user, not as root. That user may only write logs and results.
RUN useradd --create-home appuser && mkdir logs results && chown appuser logs results
USER appuser

# The port Streamlit listens on.
EXPOSE 8501

# Start the chat app. 0.0.0.0 lets requests from outside the container reach it.
# To load the documents instead: docker run --env-file .env hr-policy-app python -m src.cli.ingest
CMD ["streamlit", "run", "src/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
