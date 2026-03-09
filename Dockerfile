FROM python:3.12-slim

WORKDIR /app
RUN useradd -m -u 10001 mcpuser

COPY pyproject.toml /app/pyproject.toml
COPY src/ /app/src/
COPY indices/ /app/indices/
RUN pip install --no-cache-dir -U pip && pip install --no-cache-dir .

USER mcpuser
EXPOSE 6767

# In containers, you typically listen on all interfaces,
# BUT you publish to localhost only on the host (see compose/run command).
ENV MCP_HOST=0.0.0.0
ENV MCP_PORT=6767
ENV MCP_PATH=/mcp

CMD ["redmine-wiki-mcp"]
