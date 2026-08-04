# Changelog: NotebookLM CLI

Alle nennenswerten Änderungen an diesem Projekt werden hier dokumentiert.
Format nach [Keep a Changelog](https://keepachangelog.com/de/1.0.0/),
Versionierung nach [Semantic Versioning](https://semver.org/lang/de/).

---

## [1.0.1] - 2026-08-04

### Korrigiert

- **`notebooklm notebook delete <id>`** existierte nie als Befehl (die CLI kennt keine
  Befehlsgruppe `notebook`). Korrekt: `notebooklm delete -n <id>`. In `SKILL.md` und
  `USER-HANDBOOK.md` gefixt.
- Limits-Tabelle: Plus-Tarif hat **200** Notebooks, nicht 500 (Quelle ergänzt, Stand
  04.08.2026).
- Video-Generierung: Doku nannte nur zwei von vier `--format`-Werten und ließ
  `--style-prompt` sowie die AI-Ultra-Pflicht für `cinematic` unerwähnt, ergänzt.
- `notebooklm skill install` (installiert den Skill automatisch über die CLI selbst)
  war unbekannt, die Doku baute den Installationsweg manuell nach, jetzt als
  primärer Weg dokumentiert.
- Versionsstand vereinheitlicht: getestet gegen `notebooklm-py` **0.8.x** (vorher
  widersprüchlich 0.6.x-Pin bei gleichzeitigem Upgrade-Rat).
- Diverse falsch schließende deutsche Anführungszeichen und Geviertstriche im
  deutschen Fließtext korrigiert.

## [1.0.0] - 2026-07-08

### Erstveröffentlichung

- **`SKILL.md`**: Skill für Claude Code zur autonomen Steuerung von Google NotebookLM
  über die `notebooklm-py`-CLI (Notebooks, Quellen, Chat, Web-Research, Generierung von
  Audio/Video/Report/Quiz/Flashcards/Slide-Deck/Infografik/Mind-Map/Datentabelle, Download).
- **`USER-HANDBOOK.md`**: ausführliches, einsteigerfreundliches Handbuch mit allen
  Befehlen, einem End-to-End-Beispiel und Fehlerbehebung.
- **`README.md` / `README.en.md`**: zweisprachige Kurzanleitung (Deutsch / Englisch),
  cross-platform (macOS / Linux / Windows).
- Sinnvolle Autonomie-Regeln im Skill: lesende Befehle laufen automatisch, destruktive
  und lang laufende Aktionen (`delete`, `generate`, `download`) fragen vorher nach.

### Kompatibilität

- Entwickelt und getestet mit `notebooklm-py` **0.6.x**. NotebookLM ist eine inoffizielle
  Schnittstelle, das Verhalten kann sich mit neueren Versionen ändern.
