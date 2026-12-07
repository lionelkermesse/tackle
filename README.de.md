<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="tackle" width="420">
  </picture>
</p>

<p align="center">
  <b>Vom Ticket zum gemergten Code – mit jedem KI-Coding-Agenten, sogar mit einem lokalen Modell mit 128k-Kontextfenster.</b><br>
  Macht aus einem Tracker-Ticket eine Schritt-für-Schritt-Implementierungsanleitung, setzt sie um, reviewt die Änderung und auditiert sie.<br>
  Skills in reinem Markdown. Fortsetzbar. Nur lesend auf deinem Tracker. Nichts KI-Bezogenes landet jemals in deiner Git-Historie.
</p>

<p align="center">
  <a href="https://github.com/lionelkermesse/tackle/releases"><img alt="Release" src="https://img.shields.io/github/v/release/lionelkermesse/tackle?color=6366F1&label=release"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-14B8A6"></a>
  <a href="https://github.com/lionelkermesse/tackle/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/lionelkermesse/tackle?color=FBBF24"></a>
  <a href="https://github.com/lionelkermesse/tackle/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/lionelkermesse/tackle?color=64748B"></a>
  <img alt="Agents" src="https://img.shields.io/badge/agents-19%2B-6366F1">
  <img alt="Trackers" src="https://img.shields.io/badge/trackers-8-14B8A6">
  <img alt="Läuft auf lokalen Modellen" src="https://img.shields.io/badge/runs%20on-local%20LLMs-22C55E">
  <img alt="Context" src="https://img.shields.io/badge/context-128k%20→%201M-0EA5E9">
  <a href="https://lionelkermesse.github.io/tackle/"><img alt="Docs" src="https://img.shields.io/badge/docs-online-0F172A"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <b>Deutsch</b> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="#-schnellstart">Schnellstart</a> ·
  <a href="#-befehle">Befehle</a> ·
  <a href="#%EF%B8%8F-funktionsweise">Funktionsweise</a> ·
  <a href="#-läuft-auch-auf-lokalen-modellen-mit-kleinem-kontext">Lokale Modelle</a> ·
  <a href="https://lionelkermesse.github.io/tackle/">Dokumentation</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="#-faq">FAQ</a>
</p>

<p align="center">
  <img src="assets/demo.svg" alt="Beispielsitzung: /tackle:spec läuft, wird unterbrochen und macht dort weiter, wo es aufgehört hat" width="860">
</p>

---

## ✨ Was ist tackle?

**tackle** besteht aus sieben Skills, die ein Ticket aus deinem Tracker bis zum reviewten Code begleiten:

| | Befehl | Was du bekommst |
|---|---|---|
| 📋 | `/tackle:tickets` | Die **dir zugewiesenen Tickets**, mit ihrem Stand in tackle und dem nächsten Befehl. |
| 📝 | `/tackle:spec PROJ-1234` | Eine einsteigerfreundliche **Implementierungsanleitung**: das Warum jeder Änderung, dann der exakte Code vorher/nachher, Tests, ein manueller Testplan und die Commit-Message. Dazu den Ticket-Branch. |
| 🔁 | `/tackle:rework PROJ-1234` | Für ein Ticket, das die QA zurückgeschickt hat: **zuerst den Fehler reproduzieren**, dann eine Anleitung für den Fix auf dem Branch der nächsten Runde (`-v2`, `-v3`…). |
| 🛠️ | `/tackle:impl PROJ-1234` | Die Anleitung Schritt für Schritt **umgesetzt**, gebaut und getestet. Committet nie. |
| 🔍 | `/tackle:review 42` | Ein **Code-Review** eines MR/PR oder Branches: jeder Befund verifiziert, jeweils mit Fix-Snippet. Optional als Kommentare gepostet. |
| 📊 | `/tackle:analyse PROJ-1234` | Ein **Implementierungs-Audit**: was erledigt ist, was fehlt, Testpyramide, Zeitverlauf, verbleibende Stunden. |
| 🛡️ | `/tackle:secaudit ./repo` | Ein **Sicherheits-Audit** gegen 155 Kontrollen (OWASP Top 10, API Top 10, ASVS, CWE) mit einem Fix und einem Test pro Schwachstelle. |

Es funktioniert mit jedem Modell, das dein Agent nutzt – Claude, GPT, Gemini oder ein lokales Modell – und hält realen Bedingungen stand: Kontextfenster von nur 128k Tokens, lange Tickets mit Anhängen, Sitzungen, die unterbrochen werden, und Arbeitsumgebungen, in denen **niemals eine KI-Datei committet werden darf**.

### 🏠 Läuft auch auf lokalen Modellen mit kleinem Kontext

tackle funktioniert mit Frontier- und lokalen Modellen gleichermaßen. Wo die meisten Agenten-Workflows das riesige Fenster eines Frontier-Modells brauchen, läuft tackle auch gut auf einem **Qwen3-Coder mit 128k Tokens, bereitgestellt über vLLM** – einem Modell, das bei langen Tickets früher auf halber Strecke mit *„Context limit reached“* ausstieg. Alles an tackle ist darauf ausgelegt, dass das nicht passiert:

| Problem bei kleinem Fenster | Was tackle tut |
|---|---|
| Schon die Anweisungen füllen das Fenster | `spec` ist ein kleiner Router plus eine Datei pro Phase, die erst geladen wird, wenn diese Phase läuft (etwa 10–14k Tokens auf einmal statt ~36k für den ganzen Skill) |
| Eine große Aufgabe passt nicht hinein | Jeder Befehl misst das Fenster, schätzt den Aufwand und verteilt die Arbeit auf **frische, an das Fenster angepasste Subagenten** – oder erledigt sie in einem Durchlauf, wenn sie hineinpasst |
| Eine Komprimierung löscht, was das Modell gelernt hat | Recherche, Anforderungen, Befunde und Fortschritt werden **direkt beim Entstehen in Dateien geschrieben**; spätere Schritte lesen die Dateien, nicht das Gedächtnis des Modells |
| Die Sitzung bricht trotzdem ab | Führ denselben Befehl erneut aus: Er **setzt beim ersten unerledigten Schritt fort** |
| Ein einziger Irrweg verbraucht das ganze Budget | Jede Prüfung hat ein **Limit** (z. B. 5 Tool-Aufrufe pro Review-Befund); was sich nicht klären lässt, wird mit dem Befehl gemeldet, der es klärt |
| Build- und Test-Logs überfluten den Kontext | Die Ausgabe geht in eine Logdatei; gelesen werden nur der Exit-Code und die Fehlerzeilen |

Dieselben Skills skalieren unverändert nach oben: Auf einem Frontier-Modell mit 1M Tokens laufen sie einfach in einem Durchlauf. → [Lokale und kleine Modelle](docs/guides/context-window.md)

### Warum tackle?

- 🏠 **Jedes Modell, jedes Fenster.** Ein Frontier-Modell oder ein lokales mit 128k Tokens: Jeder Skill misst das Fenster und arbeitet entweder in einem Durchlauf oder verteilt die Arbeit auf frische Subagenten. Kein *„Context limit reached“* mehr auf halber Strecke – und auf einem 1M-Frontier-Modell läuft es einfach in einem Durchlauf.
- 💾 **Alles ist eine Datei, also lässt sich alles fortsetzen.** Jede Phase schreibt ihr Ergebnis in den Ticket-Ordner, bevor die nächste beginnt. Unterbrechung, Komprimierung oder Absturz – führ denselben Befehl erneut aus, und er macht beim ersten unerledigten Schritt weiter.
- 🧾 **Code statt Prosa.** Anleitungen zeigen echten Vorher/Nachher-Code aus deinen Dateien und echten Testcode – niemals *„füge X ein Feld hinzu“*. Ein Selbst-Audit weist jede Anleitung zurück, die das nicht tut.
- 🎯 **Nachvollziehbar.** Anforderungen sind nummeriert (`R1…Rn`, GIVEN/WHEN/THEN); jeder Schritt der Anleitung und jeder Test gibt an, welche er abdeckt (`Covers:`), und das Audit schlägt fehl, wenn eine Anforderung keinen Schritt oder keinen Test hat.
- 🔒 **Standardmäßig sicher.** Nur lesend auf Tracker, Figma und Forge. Committet nie, pusht nie. Reviews posten nur dann Kommentare, wenn du `--post` übergibst und der Vorschau zustimmst.
- 🙈 **Keine KI-Spuren in deinem Repo.** Ticket-Ordner liegen außerhalb des Repos (per Symlink in die IDE eingebunden), und ein globaler Git-Hook lehnt jeden Commit ab, der eine KI-Datei staged.
- 🤝 **Agentenunabhängig.** Reines Markdown, das kein assistentenspezifisches Tool nennt. Ein Installer bindet es in Claude Code, Codex, Gemini CLI, Cursor, opencode, Copilot CLI und [13 weitere](#-funktioniert-mit) ein.

---

## 🚀 Schnellstart

**1. Holen** – jeder dauerhafte Ordner funktioniert; `~/.local/share/tackle` ist die Konvention:

```bash
git clone https://github.com/lionelkermesse/tackle.git ~/.local/share/tackle
```

**2. Installieren** für die Agenten auf deinem Rechner – der Installer erkennt sie und lässt dich auswählen:

```bash
cd ~/.local/share/tackle && ./install.sh
```

```text
tackle — choose the agents to install for (✓ = detected on this machine):
   1) [✓] claude       Claude Code              → ~/.claude/skills
   2) [ ] codex        Codex CLI                → ~/.agents/skills
   6) [✓] opencode     opencode                 → ~/.config/opencode/skills
   …
Enter = detected (1 6)  ·  numbers e.g. 1 3 5  ·  a = all  ·  q = quit
```

> [!NOTE]
> **Nur Claude Code?** In einem Schritt installieren, ohne zu klonen:
>
> ```text
> /plugin install tackle --marketplace lionelkermesse/tackle
> ```
>
> Klonen und Installer oben decken zusätzlich alle anderen Agenten ab.

**3. Benutzen** – in Claude Code:

```text
/tackle:spec PROJ-1234
```

In anderen Agenten rufst du den Skill `tackle-spec` so auf, wie der jeweilige Agent Skills aufruft (`/tackle-spec PROJ-1234` oder *„use tackle-spec for PROJ-1234“*).

Beim ersten Lauf fragt tackle nach deinen Tracker-Zugangsdaten, falls sie fehlen, speichert sie in deinem Shell-Profil und fragt nie wieder. **Aktualisieren** später mit `git pull` – jeder Agent sieht die Änderung ohne Neuinstallation.

> [!TIP]
> Du nutzt ein lokales Modell? Teile tackle einmal sein tatsächliches Fenster mit – `--context=128k` – oder lass es von deinem Agenten auslesen. Siehe [Lokale und kleine Modelle](docs/guides/context-window.md).

---

## 🔄 Der Workflow

```mermaid
flowchart LR
    T[("🎫 Ticket")] --> S["/tackle:spec"]
    S --> G["📄 implementation-guide.md<br/>+ Branch"]
    G --> I["/tackle:impl"]
    I --> C["💻 Code-Änderungen"]
    C --> R["/tackle:review"]
    R --> Y(["✅ du committest"])
    Q{{"QA schickt es zurück"}} --> RW["/tackle:rework"]
    RW --> G
    C -. "wie ist der Stand?" .-> A["/tackle:analyse"]
```

Nutze `analyse`, wenn bereits etwas existiert und du den Stand wissen willst, und `secaudit` für ein Sicherheits-Audit eines ganzen Repositorys.

> [!IMPORTANT]
> `/tackle:review` ist ein **Code-Review** eines Branches oder MR/PR. `/tackle:rework` ist für ein **Ticket**, das die QA zurückgeschickt hat: Es reproduziert den Fehler und schreibt eine neue Anleitung für den Fix. Das sind unterschiedliche Aufgaben.

---

## 🧭 Befehle

### `/tackle:spec` – Ticket → Implementierungsanleitung

```text
/tackle:spec PROJ-1234                      # erkennt anhand der Kommentare, ob neu oder Rework
/tackle:spec PROJ-1234 --lang=fr            # Anleitung auf Französisch schreiben
/tackle:spec PROJ-1234 --clarify            # stellt mir zuerst die wichtigsten offenen Fragen
/tackle:spec PROJ-1234 --base-branch=develop
/tackle:spec PROJ-1234 --redo=guide         # Recherche behalten, Anleitung neu schreiben
```

Holt das Ticket mit seinen Kommentaren, Anhängen (PDF, Word, Excel, Screenshots), verknüpften Tickets und Figma-Mockups; untersucht die Codebasis und die lokale Datenbank; schreibt dann eine Anleitung in 11 Abschnitten: mentales Modell · Reproduktion (Rework) · offene Fragen · Überblick mit Anforderungs-Abdeckungsmatrix · Backend-Schritte · Frontend-Schritte · automatisierte Tests · Seed-Daten · manueller Testplan · Commit & PR · Fehlerbehebung. → [Vollständige Referenz](docs/commands/spec.md)

### `/tackle:rework` – ein Ticket, das zurückkam

```text
/tackle:rework PROJ-1234
```

Dieselbe Engine wie `spec`, Modus fest auf Rework: Der Fehler wird anhand der Schritte des Testers reproduziert (oder live, oder ausdrücklich als *nicht verifiziert* markiert), der Regressionstest kommt zuerst, und die Anleitung landet auf dem Branch der nächsten Runde, sodass die vorherige Runde unberührt bleibt. → [Referenz](docs/commands/rework.md)

### `/tackle:impl` – die Anleitung umsetzen

```text
/tackle:impl PROJ-1234
/tackle:impl PROJ-1234 --only=§5           # nur Backend
```

Setzt jeden Schritt um, führt die Build-Befehle und die Tests aus, hakt nach jedem Schritt einen Checkpoint ab und meldet, was für dich übrig bleibt (manuelle Tests, Seeds, offene Fragen). Ist ein anderer Branch ausgecheckt, arbeitet es in einem **Git-Worktree**, statt deinen zu wechseln. → [Referenz](docs/commands/impl.md)

### `/tackle:review` – Code-Review

```text
/tackle:review 42                           # MR/PR-Nummer (oder ihre URL)
/tackle:review                              # der aktuelle Branch
/tackle:review 42 --lang=en,fr --depth=deep
/tackle:review 42 --post                    # Befunde zusätzlich posten, Batch für Batch, nach einer Vorschau
/tackle:review 42 --post-from=latest        # vorhandene Review-Datei posten, kein neues Review
/tackle:review 42 --verify                  # wurden die Befunde behoben? eine Regression?
```

Reviewt Einheit für Einheit und schreibt jeden Befund nach `review-MR42-<pass>.en.md`, **sobald er verifiziert ist** – die Datei wächst, während du zusiehst. Jede Prüfung hat ein Zeitlimit, sodass ein zweifelhafter Befund den Lauf nicht blockieren kann. Jeder erneute Lauf ist ein neuer, nummerierter Durchgang; die Befunde des vorherigen Durchgangs werden zuerst erneut geprüft. → [Referenz](docs/commands/review.md)

### `/tackle:analyse` – Implementierungs-Audit

```text
/tackle:analyse PROJ-1234 --levels=unit,it,ui
```

Destilliert die Spezifikation in überprüfbare Punkte, führt die Testpyramide aus, durchläuft die laufende UI, rekonstruiert den Status-Zeitverlauf des Tickets und schätzt die verbleibenden Stunden sowie die Fragen an PO/BA. → [Referenz](docs/commands/analyse.md)

### `/tackle:secaudit` – Sicherheits-Audit

```text
/tackle:secaudit https://github.com/acme/shop.git -b main
/tackle:secaudit ./shop --live              # zusätzlich eine lokal laufende Instanz testen
/tackle:secaudit ./shop --verify            # erneut prüfen, ob die Befunde behoben sind
```

Jeder Stack (Java/Kotlin, Node/TypeScript, Python, .NET, Go, Ruby, PHP; React, Angular, Vue, Svelte), jeder OAuth/OIDC-Identity-Provider. Jeder Befund bekommt den Angriff, den er ermöglicht, einen Vorher/Nachher-Fix, einen Regressionstest und eine ausführbare Prüfung. → [Referenz](docs/commands/secaudit.md)

---

## 🧩 Funktioniert mit

<table>
<tr><td valign="top" width="50%">

**KI-Agenten** – ein Installer, automatisch erkannt

| Agent | Installiert als |
|---|---|
| Claude Code | natives Plugin (`/tackle:spec`) |
| Codex CLI · Gemini CLI · Antigravity | `tackle-*`-Skills |
| Cursor · Windsurf · Roo Code | `tackle-*`-Skills |
| opencode · Crush · Goose · Amp | `tackle-*`-Skills |
| GitHub Copilot CLI · JetBrains Junie | `tackle-*`-Skills |
| Qwen Code · Kiro · Factory Droid | `tackle-*`-Skills |
| Devin (Terminal) · Mistral Vibe | `tackle-*`-Skills |
| Alles, was `~/.agents/skills` liest | Cline, Warp, Zed, Pi… |

</td><td valign="top" width="50%">

**Ticket-Tracker** – nur lesend

| Tracker | Zugriff |
|---|---|
| Jira | Cloud und Data Center |
| GitHub Issues | über `gh` |
| GitLab Issues | über `glab` |
| Azure DevOps Boards | PAT |
| Linear | GraphQL, nur Queries |
| ClickUp | API-Token |
| YouTrack | Token |
| Lokale Datei / eingefügter Text | `--tracker=local` |

**Außerdem:** Figma (Mockups) · GitHub- und GitLab-MRs/PRs · OpenSpec und Spec Kit (optional).

</td></tr>
</table>

Linux, macOS und WSL. Natives Windows wird nicht unterstützt.

---

## ⚙️ Funktionsweise

### Alles ist eine Datei

Ein Ordner pro Ticket-**Runde**, außerhalb des Repos, per Symlink in deine IDE eingebunden unter `<repo>/.idea/tackle/<folder>`:

```text
~/Documents/tickets/PROJ-1234-v2/
├── PROJ-1234.md · comments.md · related-tickets.md     ticket cache (refreshed every run)
├── attachments/{jira,figma}/ · attachments.md           every file downloaded and read
├── spec-progress.md                                     checkpoint: what is done, what was decided
├── context.md · db.md                                   project and database facts
├── requirements.md · questions.md                       R1…Rn with scenarios · Q1…Qn with defaults
├── research/backend.md · frontend.md · tests.md …       the exact code at every edit site
├── guide-parts/ → implementation-guide.md · audit.md    the guide, written part by part, then checked
├── progress.md                                          impl checkpoint
└── review-MR42-0.en.md · review-MR42-1.en.md            one file per review pass
```

Genau das macht jeden Lauf **fortsetzbar**: Eine Phase gilt erst als erledigt, wenn ihre Datei existiert und ihre Prüfung besteht. Ein neuer Kommentar am Ticket aktualisiert nur die Anforderungen, die er betrifft, und schreibt nur die Teile der Anleitung neu, die sie abdecken. Füll eine `Answer:`-Zeile in `questions.md` aus, starte erneut, und nur die betroffenen Teile ändern sich.

### Kontextfenster-bewusst

```mermaid
flowchart LR
    W["Fenster W messen<br/>--context → Agent → env → 128k"] --> E["Arbeitsaufwand E schätzen"]
    E --> D{"passt in 60 % von W?"}
    D -- ja --> IN["ein Durchlauf, inline"]
    D -- "nein, Subagenten verfügbar" --> DL["frische Subagenten,<br/>Batches passend zu W"]
    D -- "keine Subagenten" --> CP["inline mit Checkpoints:<br/>Stopp bei ~70 %, erneuter Lauf setzt fort"]
```

Der Orchestrator behält nur den Checkpoint und die fünfzeiligen Antworten der Worker; die Worker lesen Dateien, nie das Gedächtnis des Orchestrators. Details: [references/context-budget.md](references/context-budget.md).

### Sicherheit

| Bereich | Regel |
|---|---|
| Tracker, Figma, Forge | **nur lesend** – HTTP GET (Linear: nur GraphQL-Queries) |
| Deine Git-Historie | tackle committet, pusht, force-pusht oder rebased nie einen veröffentlichten Branch |
| Dein Checkout | wird nie gewechselt: Ein anderer Branch wird in einem Git-Worktree bearbeitet |
| Reviews posten | nur mit `--post` / `--post-from`, nur Kommentare, nachdem du die exakte Vorschau bestätigt hast |
| KI-Dateien | bleiben außerhalb des Repos; ein globaler Pre-Commit-Hook lehnt Commits ab, die sie stagen |
| Datenbank | Container dürfen gestartet werden; Volumes und Daten werden nie gelöscht |

---

## 🔧 Konfiguration

| Variable | Zweck |
|---|---|
| `TICKET_DIR` | Wo die Ticket-Ordner liegen (Standard `~/Documents/tickets`) |
| `TACKLE_TRACKER` | Standard-Tracker, wenn die Referenz ihn nicht angibt (`jira`, `github`…) |
| Tracker-Zugangsdaten | z. B. `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN`, ein angemeldetes `gh` / `glab`, `LINEAR_API_KEY`… – werden bei der ersten Nutzung abgefragt. [Alle Tracker](docs/guides/trackers.md) |
| `FIGMA_PAT`, `FIGMA_FILE_<PROJECT>` | Optional: Design-Mockups in der Anleitung |

| Häufiges Flag | Befehle | Bedeutung |
|---|---|---|
| `--lang=<code>` | spec, rework, review, analyse | Sprache der Dokumente (`review` nimmt eine Liste: `en,fr`) |
| `--context=<tokens>` | alle | Gemessenes Fenster überschreiben (`128k`, `1m`) |
| `--ticket-dir=<path>` | alle | Ticket-Ablage für diesen Lauf |
| `--tracker=<id>` | spec, rework, analyse | Tracker erzwingen |
| `--base-branch=<branch>` | spec, rework, analyse | Basis-Branch statt automatischer Erkennung |
| `--spec[=openspec\|speckit]` | spec, rework, analyse | Zusätzlich OpenSpec-/Spec-Kit-Artefakte schreiben |
| `--restart`, `--redo=<phase>` | spec, rework | Checkpoint ignorieren / ab einer Phase neu ausführen |

Jedes Flag jedes Befehls: [docs/reference/flags.md](docs/reference/flags.md).

---

## 🧱 Funktioniert neben OpenSpec und Spec Kit

tackle übernimmt Ideen von Spec-getriebenen Tools – Zustand in Dateien, nummerierte Anforderungen mit GIVEN/WHEN/THEN-Szenarien, ein Klärungsschritt – und ergänzt, was ein ticketgetriebenes Team zusätzlich braucht: das Tracker-Ticket als Ausgangspunkt (Kommentare, Anhänge, verknüpfte Tickets), echten Vorher/Nachher-Code in der Anleitung, Code-Review und Audits sowie ein festes Budget für kleine Kontextfenster.

Wenn dein Repo bereits [OpenSpec](https://github.com/Fission-AI/OpenSpec) oder [Spec Kit](https://github.com/github/spec-kit) verwendet, übergib `--spec=openspec` oder `--spec=speckit`: tackle schreibt dann zusätzlich den Change- bzw. Feature-Ordner im eigenen Format des jeweiligen Tools, validiert ihn mit dessen eigener CLI und führt dessen Apply- oder Implement-Befehle nie für dich aus.

---

## ❓ FAQ

<details>
<summary><b>Bearbeitet tackle meinen Code?</b></summary>

Nur `/tackle:impl`, und nur das, was die Anleitung vorgibt. Es staged, committet und pusht nie – du prüfst den Diff und committest. Alle anderen Befehle greifen nur lesend auf deinen Quellcode zu.
</details>

<details>
<summary><b>Mein lokales Modell läuft ständig in „Context limit reached“. Hilft tackle?</b></summary>

Ja. Übergib `--context=128k` (oder lass tackle das Fenster deines Agenten auslesen): Lange Aufgaben werden auf Subagenten verteilt oder mit Checkpoints versehen. Bricht ein Lauf trotzdem ab, führ denselben Befehl erneut aus, und er setzt fort. Siehe [Lokale und kleine Modelle](docs/guides/context-window.md).
</details>

<details>
<summary><b>Kann es ungefragt in meinem Merge Request posten?</b></summary>

Nein. Zum Posten braucht es `--post` oder `--post-from` auf der Kommandozeile **und** deine Zustimmung zur exakten Vorschau, Batch für Batch. Es postet nur Kommentare – nie ein Approval, ein Label, einen aufgelösten Thread oder einen Merge.
</details>

<details>
<summary><b>Landen KI-Dateien in meinem Repository?</b></summary>

Nein. Ticket-Ordner liegen außerhalb des Repos und sind nur per Symlink unter einem ignorierten Pfad eingebunden. `/tackle:spec` installiert einen globalen Pre-Commit-Schutz, der jeden Commit ablehnt, der `.claude/`, `CLAUDE.md`, `AGENTS.md`, `openspec/`, `.idea/tackle/` oder ähnliche Pfade staged.
</details>

<details>
<summary><b>In welcher Sprache werden die Anleitungen geschrieben?</b></summary>

Standardmäßig auf Englisch; mit `--lang` in jeder Sprache (`--lang=fr`, `--lang=de`…). Code, Pfade, Befehle und Commit-Messages werden nie übersetzt.
</details>

<details>
<summary><b>Wie aktualisiere oder deinstalliere ich?</b></summary>

Aktualisieren: `git pull` im tackle-Ordner. Deinstallieren: `./install.sh --uninstall` – die eigentlichen Dateien bleiben, wo sie sind.
</details>

Mehr in der [Dokumentation](https://lionelkermesse.github.io/tackle/).

---

## 📚 Dokumentation

| Seite | Inhalt |
|---|---|
| [Erste Schritte](docs/getting-started.md) <sub>(die ausführliche Dokumentation ist auf Englisch)</sub> | Installation, erstes Ticket, erstes Review |
| [Befehle](docs/commands/index.md) | Eine Seite pro Befehl, jedes Flag, Praxisbeispiele |
| [Lokale und kleine Modelle](docs/guides/context-window.md) | tackle mit einem lokalen 128k-Modell betreiben |
| [Fortsetzen und Checkpoints](docs/guides/resume.md) | Was wo gespeichert wird und wie ein Lauf weitergeht |
| [Tracker und Zugangsdaten](docs/guides/trackers.md) | Jira, GitHub, GitLab, Linear… einrichten |
| [Sicherheitsmodell](docs/guides/safety.md) | Was tackle anfasst und was nicht |
| [Flags](docs/reference/flags.md) · [Projektstruktur](docs/reference/layout.md) | Jedes Flag · jede Datei dieses Repositorys |

## 🤝 Mitwirken

Issues und Pull Requests sind willkommen – lies zuerst [CONTRIBUTING.md](CONTRIBUTING.md): Die Skills sind reines Markdown, und ein paar Regeln sorgen dafür, dass sie mit jedem Agenten funktionieren.

## 📜 Lizenz

[MIT](LICENSE) – nutze es, ändere es, liefere es aus.

## ⭐ Star-Verlauf

<a href="https://star-history.com/#lionelkermesse/tackle&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date&theme=dark">
    <img alt="Star-Verlauf" src="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date" width="600">
  </picture>
</a>

<p align="center"><sub>Wenn tackle dir Zeit spart, hilft ein ⭐ anderen, es zu finden.</sub></p>
