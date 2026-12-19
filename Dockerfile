# The locked box that AI-written code runs in: just Python and pytest.
FROM python:3.12-slim
RUN pip install --no-cache-dir pytest==9.2.0
WORKDIR /work
