---
command: /kb-autoshop-ms-22
name: 'AUTOSHOP-MS: Exakte Suche: scope=autoshop-ms, image=registry.gitlab.com/ch-mc-b/autoshop/shop:2.0.0'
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
    "images": "registry.gitlab.com/ch-mc-b/autoshop/shop:2.0.0"
  },
  "limit": 20
}
Zeige Quellen und vorhandene Bildverweise. Gib an, ob weitere Seiten vorhanden sind.
