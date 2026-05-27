import contextlib
import inspect
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx
import yaml
import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Mount


SPEC_DIR = Path(__file__).resolve().parent.parent / "openapi"

SERVICE_BASE_URLS = {
    "catalog": "http://catalog:8080",
    "customer": "http://customer:8080",
    "order": "http://order:8080",
}

HOST = "0.0.0.0"
PORT = 8080


@dataclass(frozen=True)
class Operation:
    operation_id: str
    service: str
    method: str
    path: str
    base_url: str
    summary: str
    description: str
    path_params: list[str]
    query_params: list[str]
    has_body: bool


def sanitize_identifier(name: str) -> str:
    value = re.sub(r"\W", "_", name)
    if not value:
        value = "value"
    if value[0].isdigit():
        value = f"p_{value}"
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} ist keine gültige OpenAPI-YAML-Datei")
    return data


def service_name_from_file(path: Path) -> str:
    return path.stem.lower()


def get_operation_id(service: str, method: str, path: str, operation: dict[str, Any]) -> str:
    operation_id = operation.get("operationId")
    if operation_id:
        return sanitize_identifier(str(operation_id))

    cleaned_path = path.strip("/").replace("/", "_")
    cleaned_path = cleaned_path.replace("{", "").replace("}", "")
    cleaned_path = sanitize_identifier(cleaned_path)
    return sanitize_identifier(f"{service}_{method.lower()}_{cleaned_path}")


def extract_parameters(
    path_level: list[dict[str, Any]],
    operation_level: list[dict[str, Any]],
) -> tuple[list[str], list[str]]:
    path_params: list[str] = []
    query_params: list[str] = []

    for param in [*path_level, *operation_level]:
        if not isinstance(param, dict):
            continue

        name = param.get("name")
        location = param.get("in")

        if not name or not location:
            continue

        safe_name = sanitize_identifier(str(name))

        if location == "path":
            path_params.append(safe_name)
        elif location == "query":
            query_params.append(safe_name)

    return sorted(set(path_params)), sorted(set(query_params))


def has_request_body(method: str, operation: dict[str, Any]) -> bool:
    if "requestBody" in operation:
        return True
    return method.upper() in {"POST", "PUT", "PATCH"}


def load_operations() -> list[Operation]:
    if not SPEC_DIR.exists():
        raise FileNotFoundError(f"OpenAPI-Verzeichnis nicht gefunden: {SPEC_DIR}")

    operations: list[Operation] = []

    for spec_file in sorted(SPEC_DIR.glob("*.yaml")):
        service = service_name_from_file(spec_file)

        if service not in SERVICE_BASE_URLS:
            print(f"Skip {spec_file.name}: kein Base-URL-Mapping für Service '{service}'")
            continue

        spec = load_yaml(spec_file)
        paths = spec.get("paths", {})

        if not isinstance(paths, dict):
            continue

        for api_path, path_item in paths.items():
            if not isinstance(path_item, dict):
                continue

            path_level_params = path_item.get("parameters", [])
            if not isinstance(path_level_params, list):
                path_level_params = []

            for method, operation in path_item.items():
                method_lower = str(method).lower()

                if method_lower not in {"get", "post", "put", "patch", "delete"}:
                    continue

                if not isinstance(operation, dict):
                    continue

                operation_level_params = operation.get("parameters", [])
                if not isinstance(operation_level_params, list):
                    operation_level_params = []

                path_params, query_params = extract_parameters(
                    path_level=path_level_params,
                    operation_level=operation_level_params,
                )

                operation_id = get_operation_id(
                    service=service,
                    method=method_lower,
                    path=str(api_path),
                    operation=operation,
                )

                summary = str(operation.get("summary") or operation_id)
                description = str(operation.get("description") or summary)

                operations.append(
                    Operation(
                        operation_id=operation_id,
                        service=service,
                        method=method_lower.upper(),
                        path=str(api_path),
                        base_url=SERVICE_BASE_URLS[service],
                        summary=summary,
                        description=description,
                        path_params=path_params,
                        query_params=query_params,
                        has_body=has_request_body(method_lower, operation),
                    )
                )

    operation_ids = [op.operation_id for op in operations]
    duplicates = sorted({item for item in operation_ids if operation_ids.count(item) > 1})
    if duplicates:
        raise ValueError(f"Doppelte operationId gefunden: {', '.join(duplicates)}")

    return operations


def build_url(operation: Operation, arguments: dict[str, Any]) -> str:
    path = operation.path

    for param in operation.path_params:
        if param not in arguments:
            raise ValueError(f"Pfadparameter fehlt: {param}")
        path = path.replace("{" + param + "}", str(arguments[param]))

    url = f"{operation.base_url.rstrip('/')}/{path.lstrip('/')}"

    query: dict[str, Any] = {}
    for param in operation.query_params:
        if param in arguments and arguments[param] is not None:
            query[param] = arguments[param]

    if query:
        url = f"{url}?{urlencode(query, doseq=True)}"

    return url


async def call_rest_api(operation: Operation, arguments: dict[str, Any]) -> dict[str, Any]:
    url = build_url(operation, arguments)
    body = arguments.get("body")

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method=operation.method,
            url=url,
            json=body if operation.has_body else None,
            headers={"Accept": "application/json"},
        )

    content_type = response.headers.get("content-type", "")

    try:
        if "application/json" in content_type:
            payload: Any = response.json()
        else:
            payload = response.text
    except Exception:
        payload = response.text

    result = {
        "status_code": response.status_code,
        "method": operation.method,
        "url": url,
        "ok": 200 <= response.status_code < 300,
        "response": payload,
    }

    if response.status_code >= 400:
        raise RuntimeError(json.dumps(result, ensure_ascii=False))

    return result


def create_tool_function(operation: Operation):
    parameter_names = [*operation.path_params, *operation.query_params]

    if operation.has_body:
        parameter_names.append("body")

    signature_parameters = []

    for name in parameter_names:
        if name == "body":
            signature_parameters.append(
                inspect.Parameter(
                    name="body",
                    kind=inspect.Parameter.KEYWORD_ONLY,
                    default=None,
                    annotation=dict[str, Any],
                )
            )
        else:
            signature_parameters.append(
                inspect.Parameter(
                    name=name,
                    kind=inspect.Parameter.KEYWORD_ONLY,
                    default=None,
                    annotation=str,
                )
            )

    signature = inspect.Signature(
        parameters=signature_parameters,
        return_annotation=dict[str, Any],
    )

    async def tool_function(**kwargs: Any) -> dict[str, Any]:
        cleaned = {key: value for key, value in kwargs.items() if value is not None}
        return await call_rest_api(operation, cleaned)

    tool_function.__name__ = operation.operation_id
    tool_function.__doc__ = operation.description
    tool_function.__signature__ = signature

    return tool_function


def create_mcp_server() -> FastMCP:
    mcp = FastMCP(
        name="autoshop-openapi-wrapper",
        stateless_http=True,
        json_response=True,
    )

    operations = load_operations()

    print(f"OpenAPI spec dir: {SPEC_DIR}")
    print("Registered MCP tools:")

    for operation in operations:
        tool_function = create_tool_function(operation)

        mcp.tool(
            name=operation.operation_id,
            description=operation.description,
        )(tool_function)

        print(
            f"- {operation.operation_id}: "
            f"{operation.method} {operation.base_url}{operation.path}"
        )

    return mcp


mcp = create_mcp_server()


@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    async with mcp.session_manager.run():
        yield


app = Starlette(
    routes=[
        Mount("/", app=mcp.streamable_http_app()),
    ],
    lifespan=lifespan,
)

app = CORSMiddleware(
    app,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
    )