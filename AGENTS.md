# AGENTS.md — errorcodebase-Integration

Dieses Repo nutzt den geteilten Fehlercode-Standard **errorcodebase** für
nutzerfreundliche, konsistente Fehlermeldungen. Dieser Pointer macht den
Standard verfügbar — die bestehende Server-Logik bleibt unverändert.

## Quelle

- Repository: https://github.com/clauszeissler-dot/errorcodebase
- Codes (immer aktuell): `dist/registry.json` und `docs/CODES.md`
- Raw-URL der Registry:
  `https://raw.githubusercontent.com/clauszeissler-dot/errorcodebase/main/dist/registry.json`

## Regeln

1. **Nie eigene Codes erfinden.** Es werden ausschließlich Codes aus der Registry
   (`dist/registry.json`) verwendet.
2. **Jeden Fehler abbilden.** Jede interne Fehlersituation wird auf den passenden
   internen Code (z. B. `NETWORK_UNREACHABLE`, `RATE_LIMIT_EXCEEDED`) gemappt und
   zum User-Code (z. B. `AI-1958-NET`) aufgelöst.
3. **User sieht User-Code + Klartext**, nie den internen Code als Primärinfo.
   Der Text kommt aus `i18n["de"]["title"]` (bzw. `["en"]`).
4. **Reports sind PII-sicher.** Es werden NIEMALS Prompts, hochgeladene Dateien,
   Notebook-Inhalte oder personenbezogene Daten automatisch mitgesendet. Erlaubt
   sind nur: userCode, internalCode, traceId, timestamp, route, appVersion.
5. **Fallback ist `AI-1956-CORE`** (interner Code `INTERNAL_UNKNOWN`).
   Unbekanntes/Unklassifiziertes bekommt diesen Catch-all.

## Anwendung (Python)

Die Registry wird per Raw-URL gelesen (stdlib `urllib`, keine zusätzliche
Dependency). Aus jedem Eintrag werden `internal`, `code` und `i18n` genutzt:

```python
import json
import urllib.request

REGISTRY_URL = (
    "https://raw.githubusercontent.com/clauszeissler-dot/"
    "errorcodebase/main/dist/registry.json"
)
FALLBACK_INTERNAL = "INTERNAL_UNKNOWN"  # → AI-1956-CORE


def load_registry() -> dict:
    with urllib.request.urlopen(REGISTRY_URL, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resolve(internal_code: str, registry: dict, locale: str = "de") -> dict:
    by_internal = {e["internal"]: e for e in registry["codes"]}
    entry = by_internal.get(internal_code) or by_internal[FALLBACK_INTERNAL]
    return {
        "userCode": entry["code"],
        "title": entry["i18n"][locale]["title"],
    }
```

Ein eigenständiges, lauffähiges Beispiel liegt unter
`mcp-server/examples/errorcodes_example.py`.

Die vollständige, immer aktuelle Liste: `dist/registry.json` / `docs/CODES.md`
im errorcodebase-Repository.
