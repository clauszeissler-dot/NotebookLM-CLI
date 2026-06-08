# NotebookLM MCP

[🇬🇧 English](README.md) | **Deutsch**

Ein [MCP](https://modelcontextprotocol.io)-Server, der agentischen Tools (Claude Code, Claude Desktop usw.) programmatischen Zugriff auf **Google NotebookLM** gibt — Notebooks anlegen, Quellen hinzufügen, Web-Research, mit den Quellen chatten und Podcasts (Audio Overviews), Reports (inkl. Blog Post), Videos, Quizze u. v. m. generieren.

Es ist ein schlanker, sicherheitsgehärteter Wrapper um die CLI [`notebooklm-py`](https://github.com/teng-lin/notebooklm-py). Verifiziert gegen **notebooklm-py CLI v0.6.0**.

> ⚠️ NotebookLM hat keine offizielle Consumer-API. `notebooklm-py` nutzt eine reverse-engineerte, undokumentierte Schnittstelle. Sie kann brechen, wenn Google etwas ändert, und die Automatisierung eines Kontos kann gegen Googles Nutzungsbedingungen verstoßen. Nutzung auf eigenes Risiko, idealerweise mit einem dedizierten Konto.

---

## Funktionen

**21 MCP-Tools**, gruppiert:

| Bereich | Tools |
|---------|-------|
| Auth & Notebooks | `auth_check`, `list_notebooks`, `create_notebook`, `delete_notebook` |
| Quellen | `add_source`, `list_sources`, `source_fulltext`, `source_wait`, `delete_source` |
| Chat | `ask` (Antwort inkl. Quellenangaben, direkt kopierbar) |
| Research | `research` (starten), `research_status`, `research_wait` (inkl. Auto-Import der gefundenen Quellen) |
| Generierung | `generate_audio` (Podcast), `generate_video`, `generate_report`, `generate_quiz`, `generate_generic` (Mind-Map / Datentabelle / Slide-Deck / Flashcards / Infografik) |
| Artefakte & Download | `artifact_status`, `artifact_wait`, `download` |

Audio & Reports unterstützen **Format**, **Länge**, **Ausgabesprache** (z. B. Deutsch) und **Custom-Prompts** — z. B. ein *Brief*-Podcast auf Deutsch oder ein *Blog-Post*-Report.

---

## Voraussetzungen

- **Python ≥ 3.10**
- **Google Chrome** (für den einmaligen Login)
- Ein Google-Konto mit NotebookLM-Zugang
- Ein MCP-Client (z. B. Claude Code)

---

## Installation

Nutze eine **isolierte virtuelle Umgebung (venv)**, damit die Abhängigkeiten nie mit anderen Python-Tools auf deinem Rechner kollidieren.

```bash
# 1) Isolierte venv anlegen (beliebiger Ort, z. B. neben dem Repo)
python -m venv notebooklm-mcp-venv

# 2) Server-Abhängigkeiten in DIESE venv installieren
#    Windows:
notebooklm-mcp-venv\Scripts\python -m pip install -r mcp-server/requirements.txt
#    macOS/Linux:
notebooklm-mcp-venv/bin/python -m pip install -r mcp-server/requirements.txt

# 3) Playwright installieren (für den Browser-Login nötig)
notebooklm-mcp-venv\Scripts\python -m pip install playwright
```

> Der Server ruft die CLI via `sys.executable -m notebooklm` auf — also exakt mit dem Python, das den Server startet. **Keine PATH-Einrichtung nötig**, aber der Server muss mit dem Python der venv gestartet werden.

---

## Authentifizierung (einmalig)

Öffnet dein installiertes Chrome; melde dich mit deinem NotebookLM-Google-Konto an. Die Sitzung wird automatisch gespeichert (`~/.notebooklm/profiles/<profil>/storage_state.json`).

```bash
# Windows
notebooklm-mcp-venv\Scripts\python -m notebooklm login --browser chrome

# Prüfen
notebooklm-mcp-venv\Scripts\python -m notebooklm auth check --test
```

> Die Login-Sitzung läuft nach einigen Wochen ab (Google rotiert die Cookies). Wenn `auth_check` fehlschlägt, `login` erneut ausführen.

---

## In Claude Code einbinden

Lege eine `.mcp.json` im Projekt-Root an (Pfade anpassen):

```json
{
  "mcpServers": {
    "notebooklm": {
      "command": "C:\\pfad\\zu\\notebooklm-mcp-venv\\Scripts\\python.exe",
      "args": ["C:\\pfad\\zu\\NotebookLM-Skill-MCP\\mcp-server\\server.py"],
      "env": {
        "NOTEBOOKLM_DOWNLOAD_DIR": "C:\\pfad\\zu\\downloads"
      }
    }
  }
}
```

Claude Code neu starten und den Server `notebooklm` bestätigen. Danach stehen die 21 Tools bereit. (Derselbe `command`/`args`/`env`-Block funktioniert in jedem MCP-Client, z. B. in der Claude-Desktop-Konfig.)

---

## Beispiel: Research → Podcast → Blog-Post

1. `create_notebook` → die zurückgegebene `notebook_id` merken
2. `add_source` (URLs / Dateien / YouTube), dann `source_wait` bis indexiert
3. `ask` zur Lückenprüfung; `research` + `research_wait(import_all=true)` zum Schließen
4. `generate_audio` `format=brief`, `language=de` → liefert eine `task_id`
5. `artifact_wait(task_id)` → dann `download` (`artifact_type=audio`, `filename=podcast.mp3`)
6. `generate_report` `format=blog-post`, `language=de` → `artifact_wait` → `download` (`report.md`)

Die Generierung läuft asynchron (jedes `generate_*` kehrt sofort zurück). Downloads immer hinter ein `*_wait` setzen.

---

## Sicherheit

- **Über stdio (lokal) betreiben** — der Standard- und empfohlene Modus.
- **Der HTTP-Transport hat KEINE Authentifizierung.** `--transport http` nur in einem vertrauenswürdigen Netz nutzen. Der Server gibt eine Warnung aus.
- Eingaben werden validiert (Pydantic + Enums); Downloads sind auf `NOTEBOOKLM_DOWNLOAD_DIR` beschränkt (Path-Traversal-Schutz); Fehlermeldungen werden von Tokens/Pfaden bereinigt.
- Der Server handelt im Namen deines eingeloggten Google-Kontos. Bevorzugt ein dediziertes Konto nutzen und keine sensiblen Inhalte hochladen.

---

## Fehlerbehebung

| Symptom | Lösung |
|---------|--------|
| `notebooklm-py ist nicht installiert` | In **dieselbe venv** installieren, mit der der Server läuft. |
| `auth check` schlägt fehl / „Unauthorized" | `notebooklm login --browser chrome` erneut ausführen (Sitzung abgelaufen). |
| Login schlägt fehl (kein Browser) | Sicherstellen, dass `playwright` in der venv installiert ist; Chrome muss vorhanden sein (`--browser chrome`). |
| Antivirus blockiert Befehle | Heuristiken (z. B. Bitdefender `CMD:Heur...`) können bei PowerShell-Startern Fehlalarm geben. Befehle in einer einfachen `cmd.exe`/Terminal ausführen oder eine eng begrenzte Ausnahme einrichten. |
| Zwei Python-Versionen auf dem Rechner | In der `.mcp.json` immer die `python.exe` der venv explizit angeben. |
| Generierung scheint zu hängen | Sie dauert Minuten; mit `artifact_status` pollen oder mit `artifact_wait` blockieren. |

---

## Kompatibilität

Verifiziert gegen `notebooklm-py` **0.6.0**. Gepinnt auf `>=0.6,<0.7`, da 0.7.0 Breaking Changes einführt. Bei einem Versionssprung die CLI-Oberfläche neu prüfen (`python -m notebooklm <cmd> --help`).

## Lizenz

MIT — siehe [LICENSE](LICENSE).
