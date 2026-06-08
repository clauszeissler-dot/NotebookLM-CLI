# NotebookLM Automation — User Handbook

**Version 1.0.0** | Änderungen: siehe [CHANGELOG.md](CHANGELOG.md) | Tests: siehe [TEST-LOG.md](TEST-LOG.md)

## Was ist das hier?

Du kennst Google NotebookLM — das Tool in dem du Dokumente, PDFs, YouTube-Videos und Webseiten hochlädst und dann Fragen dazu stellen kannst, Podcasts generieren lässt, Quizze erstellst und vieles mehr.

Normalerweise machst du das alles per Hand in der NotebookLM-Webseite. Mit diesem Skill kannst du **Claude die Arbeit machen lassen**. Du sagst Claude z.B. "Erstelle ein Notebook, lade diese 5 URLs rein und mach einen Podcast daraus" — und Claude erledigt das für dich. Automatisch. Ohne dass du selbst klicken musst.

**Das funktioniert** weil eine Open-Source-Community (über 7.000 Entwickler auf GitHub) herausgefunden hat wie NotebookLM intern kommuniziert, und daraus ein Werkzeug gebaut hat das diese Kommunikation nachahmt. Wir nutzen dieses Werkzeug.

> **Wichtig:** Das Ganze basiert auf inoffiziellen Schnittstellen. Google kann die jederzeit ändern. Dann funktioniert es kurzzeitig nicht, bis die Community das Werkzeug anpasst. Für den täglichen Gebrauch kein Problem — aber nicht für geschäftskritische Prozesse nutzen die niemals ausfallen dürfen.

---

## Was kann ich damit machen?

Alles was NotebookLM in der Webseite kann — und einiges mehr:

**Notebooks verwalten:** Erstellen, auflisten, löschen — alles per Befehl statt per Klick.

**Wissensbasen aufbauen:** Webseiten, YouTube-Videos, PDFs, Word-Dokumente, Audiodateien und sogar Bilder als Quellen hinzufügen. Auch automatische Web-Recherche zu einem Thema starten.

**Fragen stellen:** Claude fragt NotebookLM für dich und bekommt Antworten mit Quellenangaben zurück.

**Inhalte generieren lassen:**
- Podcasts in verschiedenen Formaten (Tiefenanalyse, kurze Zusammenfassung, Debatte, Kritik)
- Videos in verschiedenen Stilen (Whiteboard, Anime, Aquarell und mehr)
- Quizze und Lernkarten mit einstellbarem Schwierigkeitsgrad
- Slide Decks als PDF oder bearbeitbare PowerPoint
- Infografiken, Mind Maps, Datentabellen, Study Guides, Blog Posts

**Extras die es NUR per Automation gibt** (nicht in der NotebookLM-Webseite):
- Quizze und Lernkarten als JSON oder Markdown exportieren
- Mind Maps als Datendatei herunterladen
- Slide Decks als bearbeitbare PowerPoint-Datei (die Webseite gibt nur PDF)
- Einzelne Folien gezielt überarbeiten
- Den kompletten Text einer Quelle abrufen

---

## Voraussetzungen

Bevor du loslegst brauchst du drei Dinge:

1. **Python** (Version 3.10 oder neuer) muss auf deinem Rechner installiert sein. Wenn du nicht weißt ob du Python hast: Öffne dein Terminal (Mac: "Terminal" App, Windows: "Eingabeaufforderung" oder "PowerShell") und tippe `python --version`. Wenn eine Versionsnummer erscheint hast du Python.

2. **Einen Google Account** mit dem du NotebookLM nutzt. Du musst dich einmalig anmelden — danach merkt sich das Tool deine Anmeldung.

3. **Claude** — entweder Claude Code auf deinem Rechner (Option 1) oder einen eigenen Server auf dem du den MCP Server betreibst (Option 2).

> **Grundlagen zu Skills und MCP** werden im Bootcamp-Video erklärt. Dort lernst du was ein Skill ist, was ein MCP Server ist und wie beides zusammenspielt. Dieses Handbook setzt dieses Grundwissen voraus.

---

## Welche Option passt zu mir?

Es gibt zwei Wege diesen Skill zu nutzen. Beide machen das Gleiche — der Unterschied ist wie du sie einrichtest.

**Option 1: Lokal auf deinem Rechner**

Du installierst das Werkzeug direkt auf deinem Rechner. Claude Code kann es dann dort nutzen. Das ist der einfachste Weg und in 5 Minuten erledigt.

Wähle diese Option wenn du alleine arbeitest und es einfach ausprobieren willst.

**Option 2: Eigener MCP Server**

Du installierst das Werkzeug auf einem Server (z.B. bei Hetzner, AWS oder auch auf deinem eigenen Rechner). Der Server stellt dann eine Schnittstelle bereit über die Claude, n8n und andere Tools auf NotebookLM zugreifen können.

Wähle diese Option wenn du mit einem Team arbeitest, Automatisierungen baust oder das Werkzeug in andere Systeme einbinden willst.

---

## Option 1: Lokal auf deinem Rechner — Schritt für Schritt

### Schritt 1: Werkzeug installieren

Öffne dein Terminal und gib diesen Befehl ein:

```bash
pip install notebooklm-py
```

Das installiert das NotebookLM-Werkzeug auf deinem Rechner. Warte bis die Installation abgeschlossen ist.

### Schritt 2: Bei Google anmelden

```bash
notebooklm login
```

Es öffnet sich dein Browser. Melde dich mit deinem Google Account an — dem Account mit dem du auch NotebookLM nutzt. Danach kannst du den Browser-Tab schließen. Diese Anmeldung merkt sich das Werkzeug — du musst das nicht jedes Mal machen.

### Schritt 3: Prüfen ob alles funktioniert

```bash
notebooklm list
```

Wenn alles geklappt hat siehst du eine Liste deiner NotebookLM Notebooks (oder eine leere Liste wenn du noch keine hast). Wenn stattdessen eine Fehlermeldung kommt, führe `notebooklm login` nochmal aus.

### Schritt 4: Skill aktivieren

```bash
notebooklm skill install
```

Das richtet den Skill für Claude Code ein. Ab jetzt kann Claude die NotebookLM-Befehle nutzen.

### Schritt 5: Ausprobieren

Jetzt kannst du Claude bitten Dinge in NotebookLM für dich zu tun. Hier ein paar Beispiele was du Claude sagen kannst:

- "Erstelle ein NotebookLM Notebook mit dem Titel Workshop KI"
- "Füge diese URL als Quelle hinzu: https://example.com"
- "Generiere einen Podcast aus dem Notebook"
- "Erstelle ein Quiz mit mittlerem Schwierigkeitsgrad"
- "Lade die Lernkarten als Markdown-Datei herunter"

Du musst keine Befehle kennen — Claude weiß welche Befehle nötig sind.

---

## Option 2: Eigener MCP Server — Schritt für Schritt

### Schritt 1: Dateien herunterladen

Lade dieses Repo herunter oder klone es mit Git:

```bash
git clone https://github.com/DEIN-REPO/notebooklm-community.git
```

Gehe dann in den MCP-Server-Ordner:

```bash
cd notebooklm-community/mcp-server
```

### Schritt 2: Alles installieren

```bash
pip install -r requirements.txt
```

Das installiert alle benötigten Pakete: das NotebookLM-Werkzeug und das MCP-Serverpaket.

### Schritt 3: Bei Google anmelden

```bash
notebooklm login
```

Es öffnet sich dein Browser. Melde dich an und schließe den Tab danach.

Prüfe ob die Anmeldung geklappt hat:

```bash
notebooklm auth check --test
```

Wenn "Authenticated" erscheint bist du startklar.

**Was wenn mein Server keinen Browser hat?** (z.B. ein gemieteter Server bei Hetzner)

Dann machst du die Anmeldung auf deinem normalen Rechner (wo du einen Browser hast) und kopierst die Anmeldedaten danach auf den Server:

Auf deinem Rechner (mit Browser):
```bash
notebooklm login
```

Dann die Anmeldedatei auf deinen Server kopieren. Ersetze `user` mit deinem Benutzernamen und `dein-server` mit der IP-Adresse oder dem Hostnamen deines Servers:
```bash
scp ~/.notebooklm/storage_state.json user@dein-server:~/.notebooklm/
```

### Schritt 4: Server starten

Für die Nutzung mit Claude Code auf demselben Rechner:
```bash
python server.py
```

Wenn andere Geräte oder Tools über das Netzwerk zugreifen sollen:
```bash
python server.py --transport http --port 8080
```

### Schritt 5: Claude mit dem Server verbinden

Öffne die Claude Desktop Einstellungen und füge unter "MCP Servers" folgendes hinzu.

Wenn der Server auf demselben Rechner läuft:
```json
{
  "mcpServers": {
    "notebooklm": {
      "command": "python",
      "args": ["/pfad/zu/mcp-server/server.py"]
    }
  }
}
```

Wenn der Server auf einem anderen Rechner läuft. Ersetze die Adresse mit der echten IP oder Domain deines Servers:
```json
{
  "mcpServers": {
    "notebooklm": {
      "url": "http://dein-server:8080/mcp"
    }
  }
}
```

Danach kannst du Claude genauso nutzen wie in Option 1 — "Erstelle ein Notebook", "Generiere einen Podcast" usw.

---

## Alle Befehle auf einen Blick

Du musst diese Befehle nicht auswendig lernen — Claude kennt sie. Aber wenn du selbst im Terminal arbeiten willst oder nachschauen möchtest was alles möglich ist, findest du hier die komplette Liste.

### Notebooks

| Was du willst | Befehl |
|---------------|--------|
| Notebook erstellen | `notebooklm create "Mein Titel"` |
| Alle Notebooks anzeigen | `notebooklm list` |
| Ein Notebook auswählen | `notebooklm use <notebook_id>` |
| Notebook löschen | `notebooklm notebook delete <id>` |

Die `<notebook_id>` ist eine lange Zeichenkette die du bekommst wenn du ein Notebook erstellst oder auflistest. Du kannst auch nur die ersten 6 Zeichen davon verwenden.

### Quellen hinzufügen

| Was du willst | Befehl |
|---------------|--------|
| Webseite hinzufügen | `notebooklm source add "https://..."` |
| YouTube-Video hinzufügen | `notebooklm source add "https://youtube.com/watch?..."` |
| Datei hinzufügen (PDF, Word, etc.) | `notebooklm source add ./meine-datei.pdf` |
| Automatische Web-Recherche | `notebooklm source add-research "Suchbegriff"` |
| Tiefe Web-Recherche | `notebooklm source add-research "Suchbegriff" --mode deep` |
| Alle Quellen anzeigen | `notebooklm source list` |
| Quelle löschen | `notebooklm source delete <source_id>` |

Unterstützte Dateitypen: PDF, Word (DOCX), Text, Markdown, Audio, Video, Bilder.

### Fragen stellen

| Was du willst | Befehl |
|---------------|--------|
| Einfache Frage | `notebooklm ask "Deine Frage hier"` |
| Antwort als Notiz speichern | `notebooklm ask "Frage" --save-as-note` |
| Gespräch fortsetzen | `notebooklm ask "Folgefrage" -c <conversation_id>` |
| Gesprächsverlauf anzeigen | `notebooklm history` |

### Inhalte generieren

| Was du willst | Befehl |
|---------------|--------|
| Podcast erstellen | `notebooklm generate audio "Instruktionen"` |
| Kurzer Podcast | `notebooklm generate audio --format brief --length short` |
| Podcast als Debatte | `notebooklm generate audio --format debate` |
| Video erstellen | `notebooklm generate video` |
| Video im Whiteboard-Stil | `notebooklm generate video --style whiteboard` |
| Slide Deck erstellen | `notebooklm generate slide-deck` |
| Quiz erstellen | `notebooklm generate quiz` |
| Schwieriges Quiz | `notebooklm generate quiz --difficulty hard` |
| Lernkarten erstellen | `notebooklm generate flashcards` |
| Infografik erstellen | `notebooklm generate infographic` |
| Mind Map erstellen | `notebooklm generate mind-map` |
| Datentabelle erstellen | `notebooklm generate data-table "Was vergleichen?"` |
| Briefing-Dokument | `notebooklm generate report --format briefing-doc` |
| Study Guide | `notebooklm generate report --format study-guide` |
| Blog Post | `notebooklm generate report --format blog-post` |

### Ergebnisse herunterladen

| Was du willst | Befehl |
|---------------|--------|
| Podcast herunterladen | `notebooklm download audio ./podcast.mp3` |
| Video herunterladen | `notebooklm download video ./video.mp4` |
| Folien als PDF | `notebooklm download slide-deck ./folien.pdf` |
| Folien als PowerPoint (bearbeitbar!) | `notebooklm download slide-deck ./folien.pptx --format pptx` |
| Quiz als Datei | `notebooklm download quiz ./quiz.json` |
| Quiz als Markdown | `notebooklm download quiz --format markdown ./quiz.md` |
| Lernkarten als Datei | `notebooklm download flashcards ./karten.json` |
| Mind Map herunterladen | `notebooklm download mind-map ./mindmap.json` |
| Datentabelle als CSV | `notebooklm download data-table ./tabelle.csv` |
| Report herunterladen | `notebooklm download report ./report.md` |
| Infografik herunterladen | `notebooklm download infographic ./infografik.png` |

---

## Beispiel: Von Null zum fertigen Schulungsmaterial

Hier ein kompletter Durchlauf — so könnte es aussehen wenn du Claude bittest Schulungsmaterial zu erstellen:

**Du sagst zu Claude:**

"Erstelle ein NotebookLM Notebook mit dem Titel 'KI-Grundlagen Workshop'. Füge diese drei URLs als Quellen hinzu: [URL1], [URL2], [URL3]. Erstelle dann ein Quiz mit mittlerem Schwierigkeitsgrad, Lernkarten und einen kurzen Podcast. Lade alles herunter."

**Claude macht dann im Hintergrund:**
1. Erstellt das Notebook
2. Fügt die drei URLs als Quellen hinzu
3. Wartet bis alle Quellen verarbeitet sind
4. Generiert das Quiz
5. Generiert die Lernkarten
6. Generiert den Podcast
7. Lädt alles als Dateien herunter

Du bekommst am Ende alle Dateien fertig geliefert.

---

## Wenn etwas nicht funktioniert

**"Authentifizierung fehlgeschlagen" oder ähnliche Auth-Fehler**

Die Anmeldung bei Google läuft nach einigen Wochen ab. Einfach nochmal `notebooklm login` eingeben und neu anmelden.

**"Rate limit" oder "zu viele Anfragen"**

NotebookLM erlaubt nur eine bestimmte Anzahl Anfragen in kurzer Zeit. Warte ein paar Minuten und versuche es nochmal.

**Podcast/Video/Quiz wird nicht fertig**

Die Generierung kann 5 bis 45 Minuten dauern — das ist normal. Prüfe den Status mit `notebooklm artifact list`. Wenn dort "COMPLETED" steht kannst du das Ergebnis herunterladen.

**Quelle wird nicht erkannt**

Prüfe ob die Datei kleiner als 200 MB ist und ob das Format unterstützt wird (PDF, DOCX, TXT, Markdown, Audio, Video, Bilder).

**Nichts funktioniert mehr, obwohl es gestern noch ging**

Google hat möglicherweise etwas an NotebookLM geändert. Führe ein Update durch: `pip install --upgrade notebooklm-py`. Siehe auch den nächsten Abschnitt zum Thema Updates.

**Der Allround-Tipp bei jedem Problem:**

Gib `notebooklm auth check --test` ein. Das prüft alles und sagt dir genau was los ist.

---

## Limits je nach NotebookLM-Plan

| Dein Plan | Notebooks | Quellen pro Notebook |
|-----------|-----------|---------------------|
| Kostenlos (Standard) | 100 | 50 |
| Plus | 500 | 100 |
| Pro | 500 | 300 |
| Ultra | 500 | 600 |

---

## Pro Tipp: Automatisch über Updates informiert werden

Die notebooklm-py Library wird regelmäßig aktualisiert — ungefähr einmal pro Woche erscheint eine neue Version mit Verbesserungen oder Fehlerbehebungen. Du willst wissen wann ein Update da ist, ohne selbst ständig nachschauen zu müssen.

**So funktioniert es in drei Schritten:**

Du richtest in einem KI-Tool deiner Wahl (Gemini, ChatGPT, Grok, Cowork — egal welches) eine wiederkehrende Prüfung ein. Das Tool schaut ob es eine neue Version gibt. Wenn ja, erstellt es dir eine fertige Nachricht die du nur in deinen Claude Chat kopieren musst. Claude führt dann das Update automatisch durch.

### Schritt 1: Prompt kopieren

Kopiere den folgenden Text in das KI-Tool deiner Wahl:

```
Du bist mein Update-Monitor für die Python-Library "notebooklm-py".

Deine Aufgabe:
1. Prüfe die aktuelle Version auf PyPI: https://pypi.org/project/notebooklm-py/
2. Prüfe die neuesten Releases auf GitHub: https://github.com/teng-lin/notebooklm-py/releases
3. Vergleiche die gefundene Version mit der letzten dir bekannten Version.

Wenn eine NEUE Version verfügbar ist:

Erstelle mir folgenden Output als Copy-Paste-Block.
Der Block muss EXAKT so formatiert sein, damit ich ihn direkt
in meinen Claude Chat kopieren kann:

---ANFANG COPY-PASTE---

Bitte führe folgendes Update für meinen NotebookLM Skill/MCP Server durch:

1. Update die notebooklm-py Library:
   pip install --upgrade notebooklm-py --break-system-packages

2. Prüfe die neue Version:
   notebooklm --version

3. Teste die Auth:
   notebooklm auth check --test

4. Zeige mir die Änderungen:
   Die neue Version ist [VERSION]. Hier die wichtigsten Änderungen:
   [CHANGELOG ZUSAMMENFASSUNG]

5. Falls es neue CLI-Befehle oder geänderte Parameter gibt:
   Aktualisiere den SKILL.md und/oder den MCP Server server.py
   mit den neuen Befehlen.

---ENDE COPY-PASTE---

Wenn KEINE neue Version verfügbar ist:
Antworte kurz: "notebooklm-py ist aktuell auf Version [VERSION]. Kein Update nötig."

Fasse die Changelog-Einträge immer auf Deutsch zusammen.
Fokus auf: Neue Features, Breaking Changes, wichtige Bugfixes.
```

### Schritt 2: Regelmäßig prüfen lassen

Je nachdem welches Tool du nutzt:

**Gemini:** Erstelle einen "Gem" mit dem Prompt als System-Instruktion. Öffne den Gem jede Woche und tippe "Prüfe auf Updates".

**ChatGPT:** Erstelle einen Custom GPT mit dem Prompt als Instructions. Öffne ihn jede Woche und tippe "Check".

**Grok:** Speichere den Prompt als Konversation und führe sie wöchentlich erneut aus.

**Cowork (Claude):** Richte eine wiederkehrende Aufgabe ein. Cowork führt den Check dann automatisch aus.

### Schritt 3: Update durchführen

Wenn dein Monitor-Tool eine neue Version meldet, bekommst du einen fertigen Text-Block. Den kopierst du einfach in deinen Claude Chat — den Chat in dem du den Skill oder MCP Server eingerichtet hast. Claude erledigt den Rest: Library aktualisieren, prüfen ob alles funktioniert, und dir sagen was sich geändert hat.

### Für Fortgeschrittene: Vollautomatisch mit n8n

Wenn du n8n nutzt (ein Automatisierungs-Tool) kannst du einen Workflow bauen der das komplett ohne dein Zutun erledigt:

```
Jeden Montag 9:00 Uhr
  → PyPI abfragen: https://pypi.org/pypi/notebooklm-py/json
  → Version aus der Antwort lesen (Feld: info.version)
  → Mit der gespeicherten Version vergleichen
  → Wenn neu: Benachrichtigung senden (Slack, E-Mail oder Telegram)
    mit dem Update-Prompt fertig zum Kopieren
  → Wenn gleich: Nichts tun
```

---

## Lizenz

Dieses Projekt ist Open Source unter MIT Lizenz. Du kannst es frei verwenden, anpassen und weitergeben.

Die zugrundeliegende notebooklm-py Library ist ebenfalls MIT-lizenziert.

NotebookLM ist ein Produkt von Google. Dieses Projekt ist nicht mit Google verbunden.
