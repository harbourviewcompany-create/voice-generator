FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng libsndfile1 && rm -rf /var/lib/apt/lists/*
COPY neural/requirements.txt neural/requirements-analysis.txt /tmp/
RUN pip install --no-cache-dir torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r /tmp/requirements.txt -r /tmp/requirements-analysis.txt && pip install --no-cache-dir https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl && pip check
COPY neural /app/neural
COPY web /app/web
RUN useradd -m -u 10001 studio
USER studio
EXPOSE 8765
CMD ["python","-m","neural.service"]
