"""
Autoshop MCP Wrapper

Liest OpenAPI-YAML-Dateien aus ../openapi und exponiert jede Operation mit
operationId als MCP-Tool. Beim Tool-Aufruf wird der passende REST-Endpunkt
gegen den internen Microservice aufgerufen, z. B. http://catalog:8080/catalog/api.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import httpx
import yaml
from mcp.server.fastmcp import FastMCP


DEFAULT_SPEC_DIR = Path(__file__).resolve().parent.parent / "openapi"
DEFAULT_TIMEOUT_SECONDS = 15.0

# Interne Kubernetes/Docker-Service-Adressen. Können per Env überschrieben werden.
# Beispiel: CATALOG_BASE_URL=http://catalog:8080
DEFAULT_BASE_URLS = {
    "catalog": "http://localhost:8080",
    "customer": "http://customer:8080",
    "order": "http://order:8080",
}


@dataclass(frozen=True)
class Operation:
    operation_id: str
    service: str
    method: str
    base_url: str
    path_template: str
    summary: str
    description: str
    parameters: list[dict[str, Any]]
    has_json_body: bool

    @property
    def url_template(self) -> str:
        return f"{self.base_url.rstrip('/')}/{self.path_template.lstrip('/')}"


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def get_spec_dir() -> Path:
    configured = os.getenv("OPENAPI_SPEC_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return DEFAULT_SPEC_DIR.resolve()


def detect_service_name(spec_path: Path, spec: dict[str, Any]) -> str:
    """Primär Dateiname, sekundär info.title."""
    stem = spec_path.stem.lower()
    for service in DEFAULT_BASE_URLS:
        if service in stem:
            return service

    title = str(spec.get("info", {}).get("title", "")).lower()
    for service in DEFAULT_BASE_URLS:
        if service in title:
            return service

    # Fallback: erster Teil der operationId oder Dateiname
    return stem.replace("-", "_")


def get_base_url(service: str, spec: dict[str, Any]) -> str:
    env_name = f"{service.upper()}_BASE_URL"
    if os.getenv(env_name):
        return os.environ[env_name].rstrip("/")

    if service in DEFAULT_BASE_URLS:
        return DEFAULT_BASE_URLS[service].rstrip("/")

    # Fallback auf ersten Server aus OpenAPI, falls kein Mapping existiert.
    servers = spec.get("servers") or []
    if servers and servers[0].get("url"):
        return str(servers[0]["url"]).rstrip("/")

    raise ValueError(f"Keine baseUrl für Service '{service}' gefunden")


def load_openapi_specs(spec_dir: Path) -> dict[str, Operation]:
    if not spec_dir.exists():
        raise FileNotFoundError(f"OpenAPI-Verzeichnis nicht gefunden: {spec_dir}")

    operations: dict[str, Operation] = {}
    files = sorted([*spec_dir.glob("*.yaml"), *spec_dir.glob("*.yml")])
    if not files:
        raise FileNotFoundError(f"Keine *.yaml/*.yml Dateien gefunden in: {spec_dir}")

    for spec_path in files:
        with spec_path.open("r", encoding="utf-8") as f:
            spec = yaml.safe_load(f) or {}

        service = detect_service_name(spec_path, spec)
        base_url = get_base_url(service, spec)

        for path_template, methods in (spec.get("paths") or {}).items():
            if not isinstance(methods, dict):
                continue

            for method, op in methods.items():
                method_lower = method.lower()
                if method_lower not in {"get", "post", "put", "patch", "delete"}:
                    continue
                if not isinstance(op, dict):
                    continue

                operation_id = op.get("operationId")
                if not operation_id:
                    operation_id = make_operation_id(service, method_lower, path_template)

                if operation_id in operations:
                    raise ValueError(
                        f"Doppelte operationId '{operation_id}' gefunden. "
                        f"operationId muss eindeutig sein. Datei: {spec_path}"
                    )

                request_body = op.get("requestBody") or {}
                has_json_body = "application/json" in (request_body.get("content") or {})

                operations[operation_id] = Operation(
                    operation_id=operation_id,
                    service=service,
                    method=method_upper(method_lower),
                    base_url=base_url,
                    path_template=str(path_template),
                    summary=str(op.get("summary") or ""),
                    description=str(op.get("description") or op.get("summary") or operation_id),
                    parameters=list(op.get("parameters") or []),
                    has_json_body=has_json_body,
                )

    return operations


def method_upper(method: str) -> str:
    return method.upper()


def make_operation_id(service: str, method: str, path_template: str) -> str:
    cleaned = path_template.strip("/") or "root"
    cleaned = cleaned.replace("{", "by_").replace("}", "")
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", cleaned)
    return f"{service}_{method}_{cleaned}".strip("_")


def openapi_type_to_python(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "str"
    t = schema.get("type")
    if t == "integer":
        return "int"
    if t == "number":
        return "float"
    if t == "boolean":
        return "bool"
    if t == "object":
        return "dict[str, Any]"
    if t == "array":
        return "list[Any]"
    return "str"


def build_tool_description(operation: Operation) -> str:
    parts = [operation.description or operation.summary or operation.operation_id]
    parts.append(f"REST: {operation.method} {operation.url_template}")
    if operation.has_json_body:
        parts.append("JSON body muss im Parameter 'body' übergeben werden.")
    return "\n".join(parts)


async def invoke_operation(operation: Operation, arguments: dict[str, Any]) -> str:
    path_values: dict[str, Any] = {}
    query_values: dict[str, Any] = {}
    body_value: Any | None = arguments.get("body") if operation.has_json_body else None

    for parameter in operation.parameters:
        name = parameter.get("name")
        location = parameter.get("in")
        if not name:
            continue

        if location == "path":
            if name not in arguments:
                raise ValueError(f"Fehlender Path-Parameter: {name}")
            path_values[name] = arguments[name]
        elif location == "query" and name in arguments:
            query_values[name] = arguments[name]

    url = operation.url_template
    for name, value in path_values.items():
        url = url.replace("{" + name + "}", httpx.QueryParams({"x": str(value)})["x"])

    timeout = float(os.getenv("HTTP_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS)))
    headers = {"Accept": "application/json"}

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.request(
            operation.method,
            url,
            params=query_values or None,
            json=body_value if operation.has_json_body else None,
            headers=headers,
        )

    content_type = response.headers.get("content-type", "")
    try:
        payload: Any
        if "application/json" in content_type.lower():
            payload = response.json()
        else:
            payload = response.text
    except Exception:
        payload = response.text

    result = {
        "status_code": response.status_code,
        "method": operation.method,
        "url": str(response.request.url),
        "ok": response.is_success,
        "response": payload,
    }

    if not response.is_success:
        # Als Tool-Result zurückgeben, nicht den MCP-Server hart abbrechen lassen.
        return json.dumps(result, ensure_ascii=False, indent=2)

    return json.dumps(result, ensure_ascii=False, indent=2)


def sanitize_identifier(name: str) -> str:
    cleaned = re.sub(r"\W", "_", name)
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"param_{cleaned}"
    return cleaned


def create_tool_function(operation: Operation) -> Callable[..., Any]:
    """Erzeugt eine echte async Funktion mit passender Signatur für FastMCP."""
    params: list[str] = []
    arg_map_entries: list[str] = []

    for parameter in operation.parameters:
        name = str(parameter.get("name") or "")
        if not name:
            continue
        if parameter.get("in") not in {"path", "query"}:
            continue

        py_name = sanitize_identifier(name)
        schema = parameter.get("schema") or {}
        py_type = openapi_type_to_python(schema)
        required = bool(parameter.get("required", False)) or parameter.get("in") == "path"

        if required:
            params.append(f"{py_name}: {py_type}")
        else:
            params.append(f"{py_name}: {py_type} | None = None")

        arg_map_entries.append(f"        {name!r}: {py_name},")

    if operation.has_json_body:
        params.append("body: dict[str, Any]")
        arg_map_entries.append("        'body': body,")

    params_source = ", ".join(params)
    function_name = sanitize_identifier(operation.operation_id)
    source = f"""
async def {function_name}({params_source}) -> str:
    arguments = {{
{chr(10).join(arg_map_entries)}
    }}
    arguments = {{k: v for k, v in arguments.items() if v is not None}}
    return await _invoke(_operation, arguments)
"""

    namespace: dict[str, Any] = {
        "Any": Any,
        "_invoke": invoke_operation,
        "_operation": operation,
    }
    exec(source, namespace)
    fn = namespace[function_name]
    fn.__name__ = operation.operation_id
    fn.__qualname__ = operation.operation_id
    fn.__doc__ = build_tool_description(operation)
    return fn


def build_mcp_server(operations: dict[str, Operation]) -> FastMCP:
    mcp = FastMCP(
        name=os.getenv("MCP_SERVER_NAME", "autoshop-openapi-wrapper"),
        json_response=env_bool("MCP_JSON_RESPONSE", True),
        host="0.0.0.0",
        port=8000,
    )    

    for operation in operations.values():
        fn = create_tool_function(operation)
        # FastMCP liest Name, Docstring und Signatur der Funktion aus.
        mcp.tool(name=operation.operation_id, description=build_tool_description(operation))(fn)

    return mcp


def print_startup_info(operations: dict[str, Operation], spec_dir: Path) -> None:
    print(f"OpenAPI spec dir: {spec_dir}", file=sys.stderr)
    print("Registered MCP tools:", file=sys.stderr)
    for op in operations.values():
        print(
            f"- {op.operation_id}: {op.method} {op.url_template}",
            file=sys.stderr,
        )


def main() -> None:
    spec_dir = get_spec_dir()
    operations = load_openapi_specs(spec_dir)
    print_startup_info(operations, spec_dir)
    mcp = build_mcp_server(operations)

    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    # FastMCP Standard: streamable-http auf /mcp, Port 8000.
    # Für lokale Client-Integration kann MCP_TRANSPORT=stdio gesetzt werden.
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
