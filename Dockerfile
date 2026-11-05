# Reproducible runtime for the simulator. No services, no ports: the image runs
# the `rdc` CLI. Example:
#   docker build -t rdc .
#   docker run --rm -v "$PWD/results:/app/results" rdc run --config configs/paper.toml --out results/paper_full
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY configs ./configs
COPY reference ./reference
RUN pip install --no-cache-dir . && useradd --create-home rdc && mkdir -p /app/results && chown rdc /app/results
USER rdc

ENTRYPOINT ["rdc"]
CMD ["--help"]
