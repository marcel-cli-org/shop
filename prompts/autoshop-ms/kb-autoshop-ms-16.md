---
command: /kb-autoshop-ms-16
name: 'AUTOSHOP-MS: Exakte Suche: scope=autoshop-ms, resource=Deployment'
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
    "resource_keys": "Deployment"
  },
  "limit": 20
}
Zeige Quellen und vorhandene Bildverweise. Gib an, ob weitere Seiten vorhanden sind.
