FROM python:3.12-slim

WORKDIR /app
RUN useradd -m -u 10001 mcpuser

COPY pyproject.toml /app/pyproject.toml
COPY src/ /app/src/
COPY indices/ /app/indices/
RUN pip install --no-cache-dir -U pip && pip install --no-cache-dir .

USER mcpuser
EXPOSE 6767

# Default mode is stdio for MCP client launchers (for example Claude Code).
CMD ["redmine-wiki-mcp"]
