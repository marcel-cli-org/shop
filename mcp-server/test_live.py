import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    server_url = "http://localhost:8000/mcp"

    print(f"Verbinde mit MCP Streamable-HTTP-Server unter: {server_url}")

    try:
        async with streamablehttp_client(server_url) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("MCP-Session erfolgreich initialisiert")

                response = await session.list_tools()

                if not response.tools:
                    print("Server antwortet, aber es wurden keine Tools registriert.")
                    return

                print(f"Gefundene Tools ({len(response.tools)}):")
                for tool in response.tools:
                    print(f"- {tool.name}")
                    print(f"  inputSchema: {json.dumps(tool.inputSchema, ensure_ascii=False)}")

                # Nimm bevorzugt ein Tool ohne required arguments
                test_tool = None
                for tool in response.tools:
                    required = tool.inputSchema.get("required", [])
                    if not required:
                        test_tool = tool
                        break

                if not test_tool:
                    print("Kein Tool ohne Pflichtparameter gefunden.")
                    print("Rufe ein Tool gezielt mit passenden Argumenten auf.")
                    return

                print(f"\nTeste Tool: {test_tool.name}")
                result = await session.call_tool(test_tool.name, arguments={})

                print("\nAntwort:")
                for item in result.content:
                    print(item)

    except Exception as e:
        print(f"Verbindungs- oder MCP-Fehler: {e}")


if __name__ == "__main__":
    asyncio.run(main())