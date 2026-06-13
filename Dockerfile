FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-mcp.txt .
RUN pip install --no-cache-dir -r requirements-mcp.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY mcp_servers/ mcp_servers/
COPY agent/ agent/
COPY samples/ samples/
COPY mcp-config.json .

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

RUN mkdir -p /app/output

# Default: generate Pilbara lithium daily brief
CMD ["python", "-m", "agent.run_brief", "给我生成一份关于 Pilbara 锂矿的今日简报", "-o", "/app/output/brief.md"]
