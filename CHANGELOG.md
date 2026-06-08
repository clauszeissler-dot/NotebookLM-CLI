# Changelog — NotebookLM Automation

Alle Änderungen an diesem Projekt werden hier dokumentiert.
Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.0.0/).
Versionierung folgt [Semantic Versioning](https://semver.org/lang/de/).

---

## [1.0.0] — 2026-03-28

### Erstveröffentlichung

**Features:**
- SKILL.md für lokale Nutzung mit Claude Code (Option 1)
- MCP Server (`server.py`) für Self-Hosted Betrieb (Option 2)
- User Handbook mit Schritt-für-Schritt-Anleitung für beide Optionen
- 15 MCP Tools: Notebook-Management, Source-Verwaltung, Chat, Research, Content-Generierung (Audio, Video, Report, Quiz, Flashcards, Slide Deck, Infografik, Mind Map, Datentabelle), Downloads
- Pro Tipp: Automatische Update-Benachrichtigung via KI-Tool-Prompt
- Basiert auf notebooklm-py v0.3.4 (CLI-Befehle verifiziert gegen Original-SKILL.md)

**Sicherheit:**
- Security Audit durchgeführt mit 8 Findings (2x Critical, 1x High, 2x Medium, 3x Low)
- Alle Findings behoben, Security Score: 89/100
- Input-Validierung via Pydantic Models mit strikten Constraints auf allen Feldern
- Enum-basierte Typisierung für alle Auswahl-Parameter (keine freien Strings)
- Sichere Dateiverwaltung mit Verzeichnis-Beschränkung und Extension-Whitelist
- Parallele Nutzung ohne geteilten State möglich
- Fehlerausgaben bereinigt von sensiblen Informationen
- Subprocess-Management mit sauberem Cleanup

**Getestet:**
- 52/52 Unit Tests bestanden (siehe TEST-LOG.md)
- Syntax- und Import-Checks bestanden
- Alle Security-Findings verifiziert behoben

**Abhängigkeiten:**
- notebooklm-py >= 0.3.4
- mcp[cli] >= 1.0.0
- pydantic >= 2.0.0
