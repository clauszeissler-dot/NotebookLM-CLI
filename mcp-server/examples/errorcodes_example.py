#!/usr/bin/env python3
"""Beispiel: errorcodebase-Fehlercodes im NotebookLM-MCP-Server nutzen.

Eigenständiges Beispiel — ändert keine bestehende Server-Logik. Es lädt die
geteilte Fehlercode-Registry per stdlib (urllib, keine zusätzliche Dependency)
und mappt einen internen Fehlercode auf den nutzersichtbaren User-Code plus
deutschen Klartext-Titel.

Quelle der Registry:
  https://github.com/clauszeissler-dot/errorcodebase
  -> dist/registry.json (Raw-URL unten)

Regeln (siehe AGENTS.md im Repo-Root):
  - Nie eigene Codes erfinden, nur Codes aus der Registry verwenden.
  - User sieht User-Code + Klartext, nie den internen Code als Primärinfo.
  - Fallback ist AI-1956-CORE (interner Code INTERNAL_UNKNOWN).

Aufruf:
  python3 mcp-server/examples/errorcodes_example.py
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

REGISTRY_URL = (
    "https://raw.githubusercontent.com/clauszeissler-dot/"
    "errorcodebase/main/dist/registry.json"
)

# Fallback-Eintrag, falls ein interner Code nicht in der Registry steht.
# INTERNAL_UNKNOWN ist in der Registry auf AI-1956-CORE abgebildet.
FALLBACK_INTERNAL = "INTERNAL_UNKNOWN"


def load_registry(url: str = REGISTRY_URL) -> dict:
    """Lädt die Registry per Raw-URL (stdlib, keine externe Dependency)."""
    req = urllib.request.Request(url, headers={"User-Agent": "errorcodes-example"})
    with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 (feste, vertrauenswürdige URL)
        return json.loads(resp.read().decode("utf-8"))


def index_by_internal(registry: dict) -> dict[str, dict]:
    """Baut eine Lookup-Tabelle interner Code -> Registry-Eintrag."""
    return {entry["internal"]: entry for entry in registry.get("codes", [])}


def resolve(internal_code: str, by_internal: dict[str, dict], locale: str = "de") -> dict:
    """Mappt einen internen Code auf User-Code + i18n-Titel.

    Fällt auf INTERNAL_UNKNOWN (-> AI-1956-CORE) zurück, wenn der interne Code
    nicht in der Registry steht.
    """
    entry = by_internal.get(internal_code) or by_internal[FALLBACK_INTERNAL]
    title = entry["i18n"][locale]["title"]
    return {
        "internalCode": entry["internal"],
        "userCode": entry["code"],
        "title": title,
    }


def main() -> int:
    try:
        registry = load_registry()
    except (urllib.error.URLError, TimeoutError) as exc:
        # Auch der Lade-Fehler bekommt eine errorcodebase-konforme Ausgabe,
        # ohne dass dafür Netzwerkzugriff nötig ist.
        print("Registry konnte nicht geladen werden (Netzwerk?).")
        print(f"  Grund: {exc}")
        print(f"  Fallback-User-Code für interne Fehler: AI-1956-CORE ({FALLBACK_INTERNAL})")
        return 1

    by_internal = index_by_internal(registry)

    # Beispielhafte interne Fehlersituationen des MCP-Servers, gemappt auf
    # interne errorcodebase-Codes. Der letzte Code existiert absichtlich nicht
    # in der Registry und demonstriert den Fallback auf AI-1956-CORE.
    sample_internal_codes = [
        "NETWORK_UNREACHABLE",      # NotebookLM/API nicht erreichbar
        "RATE_LIMIT_EXCEEDED",      # zu viele Anfragen
        "RESOURCE_NOT_FOUND",       # Notebook/Quelle nicht gefunden
        "AUTH_SESSION_EXPIRED",     # Session abgelaufen
        "SOMETHING_NOT_IN_REGISTRY"  # -> Fallback AI-1956-CORE
    ]

    print(f"errorcodebase-Registry geladen: {registry.get('count')} Codes "
          f"(Version {registry.get('version')})\n")
    for internal in sample_internal_codes:
        result = resolve(internal, by_internal, locale="de")
        print(f"intern={internal:<26} -> {result['userCode']:<14} {result['title']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
