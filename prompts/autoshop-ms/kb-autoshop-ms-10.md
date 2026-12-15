---
command: /kb-autoshop-ms-10
name: 'AUTOSHOP-MS: Exakte Suche: scope=autoshop-ms, language=python, origin=source_file, calls=main'
tags:
- kb
- edu
- autoshop-ms
- mcp-exakt
type: lookup
scope: autoshop-ms
dataset: false
filters: {}
---


Führe mit dem Modell 03 – Base + MCP die exakte Datenbankabfrage aus. Verwende das MCP-Tool scroll mit diesen Argumenten:
{
  "filters": {
    "areas": "autoshop-ms",
    "language": "python",
    "origin": "source_file",
    "chunk_type": "code_symbol"
  },
  "limit": 20,
  "any_of": {
    "symbol": "main",
    "qualified_symbol": "main"
  }
}
Zeige die ausgehenden Aufrufe aus call_sites.
Zeige Quellen und vorhandene Bildverweise. Gib an, ob weitere Seiten vorhanden sind.
