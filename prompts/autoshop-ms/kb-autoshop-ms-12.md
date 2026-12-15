---
command: /kb-autoshop-ms-12
name: 'AUTOSHOP-MS: Exakte Suche: scope=autoshop-ms, language=python, origin=source_file, callers=connect'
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
    "chunk_type": "code_symbol",
    "call_names": "connect"
  },
  "limit": 20
}
Zeige die aufrufenden Symbole und die Aufrufstellen.
Zeige Quellen und vorhandene Bildverweise. Gib an, ob weitere Seiten vorhanden sind.
