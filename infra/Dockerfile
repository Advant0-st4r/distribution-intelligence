FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY prompts ./prompts
COPY examples ./examples
RUN python -m pip install --no-cache-dir .
ENTRYPOINT ["distintel"]
CMD ["--help"]
