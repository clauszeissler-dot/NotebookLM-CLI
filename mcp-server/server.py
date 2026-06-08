"""
NotebookLM MCP Server v1.1.0
Programmatischer Zugriff auf Google NotebookLM via MCP-Protokoll.
Wrapped die notebooklm-py CLI und stellt alle Features als MCP Tools bereit.

Starten (stdio, empfohlen — lokal):
    python server.py

Starten (HTTP, remote — siehe Sicherheitshinweis!):
    python server.py --transport http --port 8080

Voraussetzung:
    Eigene venv mit notebooklm-py:
        python -m venv <venv>
        <venv>/Scripts/python -m pip install "notebooklm-py>=0.6,<0.7" "mcp[cli]" pydantic
        <venv>/Scripts/python -m notebooklm login    # Browser-Auth, einmalig

Sicherheitshinweise:
    - Die CLI wird via `sys.executable -m notebooklm` aufgerufen — d.h. exakt der
      Python-Interpreter, der DIESEN Server startet (keine PATH-Abhängigkeit).
      Server mit der venv-python starten, in der notebooklm-py installiert ist.
    - Downloads landen NUR im konfigurierten DOWNLOAD_DIR (Standard: ./downloads).
    - Alle Inputs werden via Pydantic + Enum validiert.
    - Keine race conditions: Alle Tools nutzen --notebook statt 'use'.
    - ACHTUNG HTTP-Transport: Es ist derzeit KEINE Transport-Authentifizierung
      verdrahtet. Den HTTP-Modus NUR in einem vertrauenswürdigen Netz nutzen.
      Für den Normalbetrieb stdio (lokal) verwenden.

Verifiziert gegen notebooklm-py CLI v0.6.0 (2026).
"""

__version__ = "1.1.0"

import asyncio
import json
import os
import re
import subprocess
import sys
from enum import Enum
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field, ConfigDict, field_validator

# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

# Erlaubtes Download-Verzeichnis (konfigurierbar via Env-Var)
DOWNLOAD_DIR = Path(os.environ.get("NOTEBOOKLM_DOWNLOAD_DIR", "./downloads")).resolve()
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# CLI-Aufruf gebunden an den startenden Interpreter (venv-sicher, kein PATH nötig).
NOTEBOOKLM_MODULE = [sys.executable, "-m", "notebooklm"]

# Max-Längen für Freitext-Felder
MAX_INSTRUCTION_LENGTH = 10000   # NotebookLM Custom-Prompt-Limit 2026: 10.000 Zeichen
MAX_QUESTION_LENGTH = 5000
MAX_TITLE_LENGTH = 500

# UUID-Pattern für Notebook/Source/Artifact IDs
_UUID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{6,64}$")

mcp = FastMCP("notebooklm_mcp")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def run_cli(*args: str, timeout: int = 300) -> dict:
    """Führt einen notebooklm CLI-Befehl aus und gibt das Ergebnis zurück.

    Ruft `sys.executable -m notebooklm <args>` auf (venv-gebunden).
    FIX L3: Bei Timeout wird der Subprocess explizit gekillt.
    FIX M2: Fehlermeldungen werden sanitized (keine internen Pfade/Tokens).
    """
    cmd = [*NOTEBOOKLM_MODULE, *args]
    proc = None
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=timeout
        )
        output = stdout.decode("utf-8", errors="replace").strip()
        errors = stderr.decode("utf-8", errors="replace").strip()

        if proc.returncode != 0:
            # Freundlicher Hinweis, falls notebooklm-py im Interpreter fehlt
            if "No module named" in errors and "notebooklm" in errors:
                return {
                    "success": False,
                    "error": (
                        "notebooklm-py ist im verwendeten Python nicht installiert. "
                        "In der venv installieren: python -m pip install 'notebooklm-py>=0.6,<0.7'"
                    ),
                    "exit_code": proc.returncode,
                }
            return {
                "success": False,
                "error": _sanitize_error(errors or output or f"Exit code {proc.returncode}"),
                "exit_code": proc.returncode,
            }

        # JSON parsen wenn möglich
        try:
            parsed = json.loads(output)
            return {"success": True, "data": parsed}
        except (json.JSONDecodeError, ValueError):
            return {"success": True, "output": output}

    except asyncio.TimeoutError:
        # FIX L3: Subprocess bei Timeout killen statt als Zombie laufen lassen
        if proc and proc.returncode is None:
            try:
                proc.kill()
                await proc.wait()
            except ProcessLookupError:
                pass
        return {"success": False, "error": f"Timeout nach {timeout} Sekunden"}
    except FileNotFoundError:
        return {
            "success": False,
            "error": "Python-Interpreter für notebooklm nicht gefunden.",
        }


def _sanitize_error(error_msg: str) -> str:
    """FIX M2: Entfernt sensible Informationen aus Fehlermeldungen."""
    sanitized = error_msg
    # Home-Pfad (POSIX) ersetzen
    home = str(Path.home())
    sanitized = sanitized.replace(home, "~")
    # Windows-User-Pfade generisch maskieren (C:\Users\<name>\...)
    sanitized = re.sub(r"[A-Za-z]:\\Users\\[^\\\s]+", r"~", sanitized)
    # JWT-artige Tokens (header.payload.signature) maskieren
    sanitized = re.sub(r"[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}", "[REDACTED]", sanitized)
    # Lange Base64-/Token-artige Sequenzen (inkl. =, /, +) maskieren
    sanitized = re.sub(r"[A-Za-z0-9_\-/+=]{40,}", "[REDACTED]", sanitized)
    # Limit auf 500 Zeichen
    if len(sanitized) > 500:
        sanitized = sanitized[:500] + "... (gekürzt)"
    return sanitized


def _format_result(result: dict) -> str:
    """Formatiert ein CLI-Ergebnis als String für die MCP-Response."""
    if not result["success"]:
        return f"Fehler: {result['error']}"
    if "data" in result:
        return json.dumps(result["data"], indent=2, ensure_ascii=False)
    return result.get("output", "OK")


def _validate_id(value: str) -> str:
    """Validiert dass eine ID nur sichere Zeichen enthält."""
    if not _UUID_PATTERN.match(value):
        raise ValueError("Ungültige ID: nur Buchstaben, Zahlen, _ und - erlaubt (6-64 Zeichen)")
    return value


def _safe_output_path(filename: str) -> str:
    """FIX C1: Validiert und normalisiert den Download-Pfad.

    Stellt sicher dass die Datei NUR im erlaubten DOWNLOAD_DIR landet.
    Verhindert Path Traversal (../../etc/cron.d/backdoor).
    """
    # Explizit Path Traversal und Pfad-Separatoren abfangen (Defense in Depth)
    if ".." in filename or "/" in filename or "\\" in filename:
        raise ValueError("Pfad-Separatoren und '..' sind nicht erlaubt. Nur Dateinamen angeben (z.B. 'podcast.mp3').")
    # Nur den Dateinamen nehmen, Verzeichnis-Anteile entfernen
    safe_name = Path(filename).name
    if not safe_name:
        raise ValueError("Ungültiger Dateiname")
    # Keine versteckten Dateien
    if safe_name.startswith("."):
        raise ValueError("Versteckte Dateien nicht erlaubt")
    # Nur erlaubte Erweiterungen
    allowed_extensions = {
        ".mp3", ".mp4", ".pdf", ".pptx", ".json", ".md",
        ".html", ".csv", ".png", ".jpg", ".jpeg",
    }
    suffix = Path(safe_name).suffix.lower()
    if suffix not in allowed_extensions:
        raise ValueError(f"Dateityp '{suffix}' nicht erlaubt. Erlaubt: {', '.join(sorted(allowed_extensions))}")
    # Pfad im sicheren Verzeichnis zusammenbauen
    full_path = (DOWNLOAD_DIR / safe_name).resolve()
    # FIX L (Defense in Depth): sauberer Containment-Check via is_relative_to
    if not full_path.is_relative_to(DOWNLOAD_DIR):
        raise ValueError("Pfad liegt außerhalb des erlaubten Download-Verzeichnisses")
    return str(full_path)


# ---------------------------------------------------------------------------
# Input Models — alle mit strikter Validierung
# ---------------------------------------------------------------------------

class NotebookInput(BaseModel):
    """Input für Notebook-Operationen."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(..., description="Titel des Notebooks", min_length=1, max_length=MAX_TITLE_LENGTH)


class NotebookIdInput(BaseModel):
    """Input für Operationen die eine Notebook-ID brauchen."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID (UUID oder mindestens 6 Zeichen Prefix)", min_length=6, max_length=64)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class SourceAddInput(BaseModel):
    """Input für Source-Hinzufügung."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    source: str = Field(..., description="URL, YouTube-URL oder lokaler Dateipfad", min_length=1, max_length=2000)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class SourceIdInput(BaseModel):
    """Input für Source-ID-basierte Operationen."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    source_id: str = Field(..., description="Source-ID", min_length=6, max_length=64)

    @field_validator("notebook_id", "source_id")
    @classmethod
    def validate_ids(cls, v: str) -> str:
        return _validate_id(v)


class ChatInput(BaseModel):
    """Input für Chat-Operationen."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    question: str = Field(..., description="Frage an die Sources", min_length=1, max_length=MAX_QUESTION_LENGTH)
    source_ids: Optional[list[str]] = Field(default=None, description="Optionale Liste von Source-IDs", max_length=50)
    conversation_id: Optional[str] = Field(default=None, description="Conversation-ID um ein Gespräch fortzusetzen", max_length=64)
    save_as_note: bool = Field(default=False, description="Antwort als Notiz im Notebook speichern")

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)

    @field_validator("source_ids")
    @classmethod
    def validate_source_ids(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v:
            for sid in v:
                _validate_id(sid)
        return v


class AudioFormat(str, Enum):
    DEEP_DIVE = "deep-dive"
    BRIEF = "brief"
    CRITIQUE = "critique"
    DEBATE = "debate"


class AudioLength(str, Enum):
    SHORT = "short"
    DEFAULT = "default"
    LONG = "long"


class GenerateAudioInput(BaseModel):
    """Input für Audio/Podcast-Generierung."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    instructions: Optional[str] = Field(default=None, description="Custom Instruktionen für den Podcast", max_length=MAX_INSTRUCTION_LENGTH)
    format: AudioFormat = Field(default=AudioFormat.DEEP_DIVE, description="Podcast-Format")
    length: AudioLength = Field(default=AudioLength.DEFAULT, description="Podcast-Länge")
    language: Optional[str] = Field(default=None, description="Ausgabesprache (z.B. 'de', 'en')", max_length=10, pattern=r"^[a-zA-Z_]{2,10}$")
    source_ids: Optional[list[str]] = Field(default=None, description="Nur bestimmte Sources nutzen", max_length=50)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class VideoFormat(str, Enum):
    EXPLAINER = "explainer"
    BRIEF = "brief"


class VideoStyle(str, Enum):
    AUTO = "auto"
    CLASSIC = "classic"
    WHITEBOARD = "whiteboard"
    KAWAII = "kawaii"
    ANIME = "anime"
    WATERCOLOR = "watercolor"
    RETRO_PRINT = "retro-print"
    HERITAGE = "heritage"
    PAPER_CRAFT = "paper-craft"


class GenerateVideoInput(BaseModel):
    """Input für Video-Generierung."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    instructions: Optional[str] = Field(default=None, description="Custom Instruktionen", max_length=MAX_INSTRUCTION_LENGTH)
    format: VideoFormat = Field(default=VideoFormat.EXPLAINER, description="Video-Format")
    style: VideoStyle = Field(default=VideoStyle.AUTO, description="Visueller Stil")
    language: Optional[str] = Field(default=None, description="Ausgabesprache (z.B. 'de', 'en')", max_length=10, pattern=r"^[a-zA-Z_]{2,10}$")
    source_ids: Optional[list[str]] = Field(default=None, description="Nur bestimmte Sources nutzen", max_length=50)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class ReportFormat(str, Enum):
    BRIEFING_DOC = "briefing-doc"
    STUDY_GUIDE = "study-guide"
    BLOG_POST = "blog-post"
    CUSTOM = "custom"


class GenerateReportInput(BaseModel):
    """Input für Report-Generierung."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    format: ReportFormat = Field(default=ReportFormat.BRIEFING_DOC, description="Report-Format")
    append: Optional[str] = Field(default=None, description="Zusätzliche Instruktionen (nur für nicht-custom Formate)", max_length=MAX_INSTRUCTION_LENGTH)
    instructions: Optional[str] = Field(default=None, description="Beschreibung für --format custom (eigener Report)", max_length=MAX_INSTRUCTION_LENGTH)
    language: Optional[str] = Field(default=None, description="Ausgabesprache (z.B. 'de', 'en')", max_length=10, pattern=r"^[a-zA-Z_]{2,10}$")
    source_ids: Optional[list[str]] = Field(default=None, description="Nur bestimmte Sources nutzen", max_length=50)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class QuizDifficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuizQuantity(str, Enum):
    FEWER = "fewer"
    STANDARD = "standard"
    MORE = "more"


class GenerateQuizInput(BaseModel):
    """Input für Quiz-Generierung."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    difficulty: QuizDifficulty = Field(default=QuizDifficulty.MEDIUM, description="Schwierigkeitsgrad")
    quantity: QuizQuantity = Field(default=QuizQuantity.STANDARD, description="Anzahl der Fragen")
    source_ids: Optional[list[str]] = Field(default=None, description="Nur bestimmte Sources nutzen", max_length=50)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class DownloadType(str, Enum):
    AUDIO = "audio"
    VIDEO = "video"
    SLIDE_DECK = "slide-deck"
    REPORT = "report"
    MIND_MAP = "mind-map"
    DATA_TABLE = "data-table"
    QUIZ = "quiz"
    FLASHCARDS = "flashcards"
    INFOGRAPHIC = "infographic"


class DownloadFormat(str, Enum):
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"
    PPTX = "pptx"


# Nur diese Download-Typen akzeptieren ein --format Flag (CLI 0.6.0).
_FORMAT_AWARE_DOWNLOADS = {
    DownloadType.QUIZ, DownloadType.FLASHCARDS, DownloadType.SLIDE_DECK,
}


class DownloadInput(BaseModel):
    """Input für Artefakt-Downloads.

    FIX C1: output_path wird gegen erlaubtes Verzeichnis validiert.
    """
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    artifact_type: DownloadType = Field(..., description="Typ des Artefakts")
    filename: str = Field(..., description="Dateiname für die Ausgabe (z.B. 'podcast.mp3'). Wird im sicheren Download-Verzeichnis gespeichert.", min_length=1, max_length=255)
    format: Optional[DownloadFormat] = Field(default=None, description="Format (json/markdown/html für Quiz/Flashcards, pptx für Slides). Wird nur für quiz/flashcards/slide-deck verwendet.")

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        if "/" in v or "\\" in v or ".." in v:
            raise ValueError("Dateiname darf keine Pfad-Separatoren oder '..' enthalten")
        return v


class GenerableArtifactType(str, Enum):
    MIND_MAP = "mind-map"
    DATA_TABLE = "data-table"
    SLIDE_DECK = "slide-deck"
    FLASHCARDS = "flashcards"
    INFOGRAPHIC = "infographic"


class GenerateGenericInput(BaseModel):
    """Input für generische Generierung (mind-map, data-table, slide-deck, flashcards, infographic)."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    artifact_type: GenerableArtifactType = Field(..., description="Typ: mind-map, data-table, slide-deck, flashcards, infographic")
    instructions: Optional[str] = Field(default=None, description="Beschreibung oder Instruktionen (erforderlich für data-table)", max_length=MAX_INSTRUCTION_LENGTH)
    source_ids: Optional[list[str]] = Field(default=None, description="Nur bestimmte Sources nutzen", max_length=50)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class ResearchMode(str, Enum):
    FAST = "fast"
    DEEP = "deep"


class ResearchSource(str, Enum):
    WEB = "web"
    DRIVE = "drive"


class ResearchInput(BaseModel):
    """Input für Web-Research (startet die Recherche, kehrt sofort zurück)."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    query: str = Field(..., description="Suchanfrage", min_length=1, max_length=1000)
    mode: ResearchMode = Field(default=ResearchMode.FAST, description="Research-Modus")
    research_from: ResearchSource = Field(default=ResearchSource.WEB, description="Suchquelle: web oder drive")

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class ResearchWaitInput(BaseModel):
    """Input um auf den Abschluss einer Recherche zu warten und Sources zu importieren."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    import_all: bool = Field(default=True, description="Gefundene Sources nach Abschluss importieren")
    cited_only: bool = Field(default=False, description="Mit import_all: nur zitierte Sources importieren")
    timeout: int = Field(default=600, description="Maximale Wartezeit in Sekunden", ge=10, le=3000)

    @field_validator("notebook_id")
    @classmethod
    def validate_notebook_id(cls, v: str) -> str:
        return _validate_id(v)


class WaitInput(BaseModel):
    """Input für Wait-Operationen auf Source/Artifact."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    notebook_id: str = Field(..., description="Notebook-ID", min_length=6, max_length=64)
    target_id: str = Field(..., description="Source-ID bzw. Artifact-ID (auch Prefix möglich)", min_length=6, max_length=64)
    timeout: int = Field(default=300, description="Maximale Wartezeit in Sekunden", ge=10, le=3000)

    @field_validator("notebook_id", "target_id")
    @classmethod
    def validate_ids(cls, v: str) -> str:
        return _validate_id(v)


# ---------------------------------------------------------------------------
# Helper: --notebook Flag statt 'use' (FIX H1)
# ---------------------------------------------------------------------------

def _nb_args(notebook_id: str) -> list[str]:
    """FIX H1: Gibt ['--notebook', id] zurück statt 'use' aufzurufen.

    Vermeidet Race Conditions bei parallelen Requests.
    """
    return ["--notebook", notebook_id]


# ---------------------------------------------------------------------------
# MCP Tools — Auth / Notebooks
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_auth_check",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def auth_check() -> str:
    """Prüft ob die NotebookLM-Authentifizierung funktioniert (mit Netzwerk-Test)."""
    result = await run_cli("auth", "check", "--test", "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_list_notebooks",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def list_notebooks() -> str:
    """Listet alle NotebookLM Notebooks auf (ID, Titel)."""
    result = await run_cli("list", "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_create_notebook",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def create_notebook(params: NotebookInput) -> str:
    """Erstellt ein neues NotebookLM Notebook. Gibt die Notebook-ID zurück."""
    result = await run_cli("create", params.title, "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_delete_notebook",
    annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True},
)
async def delete_notebook(params: NotebookIdInput) -> str:
    """Löscht ein NotebookLM Notebook. DESTRUKTIV — kann nicht rückgängig gemacht werden."""
    # FIX: 'delete' ist top-level (keine 'notebook'-Gruppe); -n Flag + -y (Bestätigung überspringen).
    result = await run_cli("delete", *_nb_args(params.notebook_id), "-y", "--json")
    return _format_result(result)


# ---------------------------------------------------------------------------
# MCP Tools — Sources
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_add_source",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def add_source(params: SourceAddInput) -> str:
    """Fügt eine Source (URL, YouTube, Datei) zu einem Notebook hinzu. Typ wird automatisch erkannt."""
    result = await run_cli(
        "source", "add", params.source,
        *_nb_args(params.notebook_id), "--json"
    )
    return _format_result(result)


@mcp.tool(
    name="notebooklm_list_sources",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def list_sources(params: NotebookIdInput) -> str:
    """Listet alle Sources in einem Notebook auf (inkl. Status: processing/ready/error)."""
    result = await run_cli("source", "list", *_nb_args(params.notebook_id), "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_source_fulltext",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def source_fulltext(params: SourceIdInput) -> str:
    """Ruft den vollen indexierten Text einer Source ab. Feature nur per API verfügbar."""
    result = await run_cli(
        "source", "fulltext", params.source_id,
        *_nb_args(params.notebook_id), "--json"
    )
    return _format_result(result)


@mcp.tool(
    name="notebooklm_source_wait",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def source_wait(params: WaitInput) -> str:
    """Wartet bis eine Source fertig verarbeitet (indexiert) ist. Blockiert bis ready/failed/timeout."""
    result = await run_cli(
        "source", "wait", params.target_id,
        *_nb_args(params.notebook_id), "--timeout", str(params.timeout), "--json",
        timeout=params.timeout + 30,
    )
    return _format_result(result)


@mcp.tool(
    name="notebooklm_delete_source",
    annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True},
)
async def delete_source(params: SourceIdInput) -> str:
    """Löscht eine Source aus einem Notebook."""
    # FIX: -y nötig, sonst wartet die CLI auf eine Bestätigung und blockiert.
    result = await run_cli(
        "source", "delete", params.source_id,
        *_nb_args(params.notebook_id), "-y"
    )
    return _format_result(result)


# ---------------------------------------------------------------------------
# MCP Tools — Chat
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_ask",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def ask(params: ChatInput) -> str:
    """Stellt eine Frage an die Sources eines Notebooks. Gibt Antwort mit Referenzen zurück (kopierbar)."""
    args = ["ask", *_nb_args(params.notebook_id), "--json"]
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    if params.conversation_id:
        args.extend(["-c", params.conversation_id])
    if params.save_as_note:
        args.append("--save-as-note")
    # Frage als positionales Argument NACH den Optionen, getrennt mit '--'
    # (verhindert Fehlinterpretation, falls die Frage mit '-' beginnt).
    args.extend(["--", params.question])
    result = await run_cli(*args)
    return _format_result(result)


# ---------------------------------------------------------------------------
# MCP Tools — Research
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_research",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def research(params: ResearchInput) -> str:
    """Startet Web-/Drive-Research (kehrt sofort zurück). Danach mit notebooklm_research_wait abschließen/importieren."""
    args = [
        "source", "add-research",
        "--mode", params.mode.value,
        "--from", params.research_from.value,
        "--no-wait",
        *_nb_args(params.notebook_id),
        "--json",
        "--", params.query,
    ]
    result = await run_cli(*args, timeout=120)
    return _format_result(result)


@mcp.tool(
    name="notebooklm_research_status",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def research_status(params: NotebookIdInput) -> str:
    """Zeigt den Status der laufenden Recherche (in progress / completed / not running)."""
    result = await run_cli("research", "status", *_nb_args(params.notebook_id), "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_research_wait",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def research_wait(params: ResearchWaitInput) -> str:
    """Wartet bis die Recherche abgeschlossen ist und importiert (optional) die gefundenen Sources."""
    args = [
        "research", "wait",
        *_nb_args(params.notebook_id),
        "--timeout", str(params.timeout),
        "--json",
    ]
    if params.import_all:
        args.append("--import-all")
        if params.cited_only:
            args.append("--cited-only")
    result = await run_cli(*args, timeout=params.timeout + 60)
    return _format_result(result)


# ---------------------------------------------------------------------------
# MCP Tools — Generierung
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_generate_audio",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def generate_audio(params: GenerateAudioInput) -> str:
    """Generiert einen Podcast / Audio Overview. Kehrt sofort zurück (task_id); mit artifact_wait abwarten, dann download."""
    args = [
        "generate", "audio",
        "--format", params.format.value,
        "--length", params.length.value,
        *_nb_args(params.notebook_id),
        "--json",
    ]
    if params.language:
        args.extend(["--language", params.language])
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    if params.instructions:
        args.extend(["--", params.instructions])
    result = await run_cli(*args)
    return _format_result(result)


@mcp.tool(
    name="notebooklm_generate_video",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def generate_video(params: GenerateVideoInput) -> str:
    """Generiert ein Video Overview. Kehrt sofort zurück (task_id)."""
    args = [
        "generate", "video",
        "--format", params.format.value,
        "--style", params.style.value,
        *_nb_args(params.notebook_id),
        "--json",
    ]
    if params.language:
        args.extend(["--language", params.language])
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    if params.instructions:
        args.extend(["--", params.instructions])
    result = await run_cli(*args)
    return _format_result(result)


@mcp.tool(
    name="notebooklm_generate_report",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def generate_report(params: GenerateReportInput) -> str:
    """Generiert einen Report (Briefing Doc, Study Guide, Blog Post, Custom). Kehrt sofort zurück (task_id)."""
    args = [
        "generate", "report",
        "--format", params.format.value,
        *_nb_args(params.notebook_id),
        "--json",
    ]
    if params.language:
        args.extend(["--language", params.language])
    if params.append and params.format != ReportFormat.CUSTOM:
        args.extend(["--append", params.append])
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    # Beschreibung (positional) nur für --format custom sinnvoll
    if params.instructions and params.format == ReportFormat.CUSTOM:
        args.extend(["--", params.instructions])
    result = await run_cli(*args)
    return _format_result(result)


@mcp.tool(
    name="notebooklm_generate_quiz",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def generate_quiz(params: GenerateQuizInput) -> str:
    """Generiert ein Quiz aus den Notebook-Sources. Kehrt sofort zurück (task_id)."""
    args = [
        "generate", "quiz",
        "--difficulty", params.difficulty.value,
        "--quantity", params.quantity.value,
        *_nb_args(params.notebook_id),
        "--json",
    ]
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    result = await run_cli(*args)
    return _format_result(result)


@mcp.tool(
    name="notebooklm_generate_generic",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def generate_generic(params: GenerateGenericInput) -> str:
    """Generiert Artefakte: mind-map, data-table, slide-deck, flashcards, infographic. Kehrt sofort zurück (task_id)."""
    args = ["generate", params.artifact_type.value, *_nb_args(params.notebook_id), "--json"]
    if params.source_ids:
        for sid in params.source_ids:
            args.extend(["-s", sid])
    if params.instructions:
        args.extend(["--", params.instructions])
    result = await run_cli(*args)
    return _format_result(result)


# ---------------------------------------------------------------------------
# MCP Tools — Artefakte / Downloads
# ---------------------------------------------------------------------------

@mcp.tool(
    name="notebooklm_artifact_status",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def artifact_status(params: NotebookIdInput) -> str:
    """Zeigt den Status aller Artefakte in einem Notebook (Polling-Variante)."""
    result = await run_cli("artifact", "list", *_nb_args(params.notebook_id), "--json")
    return _format_result(result)


@mcp.tool(
    name="notebooklm_artifact_wait",
    annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def artifact_wait(params: WaitInput) -> str:
    """Blockiert bis ein Artefakt (Audio/Report/...) fertig generiert ist (completed/failed/timeout).

    target_id ist die task_id aus generate_* bzw. die Artifact-ID aus artifact_status.
    """
    result = await run_cli(
        "artifact", "wait", params.target_id,
        *_nb_args(params.notebook_id), "--timeout", str(params.timeout), "--json",
        timeout=params.timeout + 30,
    )
    return _format_result(result)


@mcp.tool(
    name="notebooklm_download",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def download(params: DownloadInput) -> str:
    """Lädt ein generiertes Artefakt herunter. Dateien landen im sicheren Download-Verzeichnis."""
    # FIX C1: Path Traversal Prevention
    try:
        safe_path = _safe_output_path(params.filename)
    except ValueError as e:
        return f"Fehler: {e}"

    args = ["download", params.artifact_type.value]
    # --format nur für Typen, die es akzeptieren (quiz/flashcards/slide-deck).
    if params.format and params.artifact_type in _FORMAT_AWARE_DOWNLOADS:
        args.extend(["--format", params.format.value])
    args.extend([safe_path, *_nb_args(params.notebook_id), "--force"])
    result = await run_cli(*args, timeout=180)

    if result["success"]:
        return f"Download erfolgreich: {safe_path}"
    return _format_result(result)


# ---------------------------------------------------------------------------
# Server Start
# ---------------------------------------------------------------------------

def _startup_check() -> None:
    """Prüft beim Start, dass notebooklm-py im verwendeten Interpreter erreichbar ist."""
    try:
        r = subprocess.run(
            [*NOTEBOOKLM_MODULE, "--version"],
            capture_output=True, text=True, timeout=30,
        )
        if r.returncode == 0:
            print(f"✅ notebooklm-py erkannt: {r.stdout.strip()} (Interpreter: {sys.executable})", file=sys.stderr)
        else:
            print(
                "⚠️  'notebooklm --version' fehlgeschlagen. Ist notebooklm-py in DIESEM Python installiert?\n"
                f"    Interpreter: {sys.executable}\n"
                f"    Meldung: {(r.stderr or r.stdout).strip()[:200]}",
                file=sys.stderr,
            )
    except Exception as e:  # noqa: BLE001 — Startup-Diagnose darf nie crashen
        print(f"⚠️  Startup-Check fehlgeschlagen: {e}", file=sys.stderr)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NotebookLM MCP Server")
    parser.add_argument(
        "--transport", choices=["stdio", "http"], default="stdio",
        help="Transport: stdio (lokal, empfohlen) oder http (remote)"
    )
    parser.add_argument(
        "--port", type=int, default=8080,
        help="Port für HTTP-Transport (Standard: 8080)"
    )
    args = parser.parse_args()

    _startup_check()

    if args.transport == "http":
        # HINWEIS: Es ist KEINE Transport-Authentifizierung verdrahtet.
        # Jeder, der den Port erreicht, kann alle Tools im Namen des
        # eingeloggten Google-Kontos nutzen. Nur in vertrauenswürdigem Netz!
        print(
            "⚠️  HTTP-Transport ohne Authentifizierung. NUR in vertrauenswürdigem Netz nutzen.\n"
            "   Für den Normalbetrieb stdio (lokal) verwenden.",
            file=sys.stderr,
        )
        mcp.run(transport="streamable_http", port=args.port)
    else:
        mcp.run()
