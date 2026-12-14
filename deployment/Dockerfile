# NOT EXECUTED on the development machine (Docker not installed). Reproducible API image.
FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev
COPY backend ./backend
COPY frontend ./frontend
COPY configs ./configs
# data/ and results/ are mounted at run time (not baked into the image)
EXPOSE 8000
CMD [".venv/bin/uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
