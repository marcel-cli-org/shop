FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OPENAPI_SPEC_DIR=/app/openapi \
    MCP_TRANSPORT=streamable-http \
    CATALOG_BASE_URL=http://catalog:8080 \
    CUSTOMER_BASE_URL=http://customer:8080 \
    ORDER_BASE_URL=http://order:8080

WORKDIR /app

COPY mcp-server/requirements.txt /app/mcp-server/requirements.txt
RUN pip install --no-cache-dir -r /app/mcp-server/requirements.txt

COPY mcp-server/server.py /app/mcp-server/server.py
COPY openapi /app/openapi

EXPOSE 8000

CMD ["python", "/app/mcp-server/server.py"]
