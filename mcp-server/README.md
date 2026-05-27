# Autoshop MCP Wrapper

Separater MCP-Server vor den bestehenden Autoshop-REST-Microservices.

Der Server liest OpenAPI-Dateien aus `../openapi` und stellt jede Operation mit `operationId` als MCP-Tool bereit. Der eigentliche Aufruf geht danach an das REST-API.

## Erwartete Struktur
    
    autoshop-ms/
    ├── shop/openapi/
    │   ├── catalog.yaml
    │   ├── customer.yaml
    │   └── order.yaml
    └── shop/mcp-server/
        ├── server.py
        ├── requirements.txt
        └── Dockerfile


Default-Pfade und Services:

```text
OPENAPI_SPEC_DIR=../openapi
CATALOG_BASE_URL=http://catalog:8080
CUSTOMER_BASE_URL=http://customer:8080
ORDER_BASE_URL=http://order:8080
MCP_TRANSPORT=streamable-http
```

## Erzeugte MCP-Tools aus deinen YAMLs

```text
catalog_list_items   -> GET    http://catalog:8080/catalog/api
catalog_get_item     -> GET    http://catalog:8080/catalog/api/{itemId}
customer_list_items  -> GET    http://customer:8080/customer/api
customer_get_item    -> GET    http://customer:8080/customer/api/{item_id}
order_list_items     -> GET    http://order:8080/order/api
order_new            -> POST   http://order:8080/order/api
order_get_item       -> GET    http://order:8080/order/api/{orderId}
order_update         -> PUT    http://order:8080/order/api/{orderId}
order_delete         -> DELETE http://order:8080/order/api/{orderId}
```

Für `POST` und `PUT` wird ein JSON-Parameter `body` erwartet.

Beispiel `order_new`:

```json
{
  "body": {
    "product_id": 1,
    "quantity": 2,
    "customer_id": 1
  }
}
```

## Lokal starten

Aus dem Verzeichnis `mcp-server`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

Git/Bash

    python -m venv .venv
    source .venv/Scripts/activate
    pip install -r requirements.txt
    python server.py

Der MCP-Endpunkt ist danach:

```text
http://localhost:8000/mcp
```

Für stdio:

```bash
MCP_TRANSPORT=stdio python server.py
```

## Docker Build

Wichtig: Den Build aus dem Root-Verzeichnis `autoshop-ms` starten, damit Docker sowohl `mcp-server` als auch `openapi` sieht.

```bash
docker build -f mcp-server/Dockerfile -t autoshop-mcp-wrapper:latest .
docker run --rm -p 8000:8000 autoshop-mcp-wrapper:latest
```

## Kubernetes Deployment

```bash
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: autoshop-mcp-wrapper
spec:
  replicas: 1
  selector:
    matchLabels:
      app: autoshop-mcp-wrapper
  template:
    metadata:
      labels:
        app: autoshop-mcp-wrapper
    spec:
      containers:
        - name: autoshop-mcp-wrapper
          image: autoshop-mcp-wrapper:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 8000
          env:
            - name: OPENAPI_SPEC_DIR
              value: /app/openapi
            - name: MCP_TRANSPORT
              value: streamable-http
            - name: CATALOG_BASE_URL
              value: http://catalog:8080
            - name: CUSTOMER_BASE_URL
              value: http://customer:8080
            - name: ORDER_BASE_URL
              value: http://order:8080
---
apiVersion: v1
kind: Service
metadata:
  name: autoshop-mcp-wrapper
spec:
  selector:
    app: autoshop-mcp-wrapper
  ports:
    - name: http
      port: 8000
      targetPort: 8000
EOF
```

## Testen

Mittels test_live.py

    python test_live-py
    
Vorher muss catalog_service.py gestartet sein, ansonsten schlägt der letzte Call fehl.
    
