<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="tackle" width="420">
  </picture>
</p>

<p align="center">
  <b>Del ticket al código fusionado — con cualquier agente de programación con IA, incluso un modelo local con una ventana de contexto de 128k.</b><br>
  Convierte un ticket de tu gestor en una guía de implementación paso a paso, aplícala, revisa el cambio y audítalo.<br>
  Skills en Markdown plano. Reanudables. Solo lectura sobre tu gestor de tickets. Nada relacionado con la IA llega jamás a tu historial de git.
</p>

<p align="center">
  <a href="https://github.com/lionelkermesse/tackle/releases"><img alt="Release" src="https://img.shields.io/github/v/release/lionelkermesse/tackle?color=6366F1&label=release"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-14B8A6"></a>
  <a href="https://github.com/lionelkermesse/tackle/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/lionelkermesse/tackle?color=FBBF24"></a>
  <a href="https://github.com/lionelkermesse/tackle/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/lionelkermesse/tackle?color=64748B"></a>
  <img alt="Agents" src="https://img.shields.io/badge/agents-19%2B-6366F1">
  <img alt="Trackers" src="https://img.shields.io/badge/trackers-8-14B8A6">
  <img alt="Runs on local models" src="https://img.shields.io/badge/runs%20on-local%20LLMs-22C55E">
  <img alt="Context" src="https://img.shields.io/badge/context-128k%20→%201M-0EA5E9">
  <a href="https://lionelkermesse.github.io/tackle/"><img alt="Docs" src="https://img.shields.io/badge/docs-online-0F172A"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <b>Español</b>
</p>

<p align="center">
  <a href="#-inicio-rápido">Inicio rápido</a> ·
  <a href="#-comandos">Comandos</a> ·
  <a href="#%EF%B8%8F-cómo-funciona">Cómo funciona</a> ·
  <a href="#-también-funciona-con-modelos-locales-con-poco-contexto">Modelos locales</a> ·
  <a href="https://lionelkermesse.github.io/tackle/">Documentación</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="#-preguntas-frecuentes">Preguntas frecuentes</a>
</p>

<p align="center">
  <img src="assets/demo.svg" alt="Sesión de ejemplo: /tackle:spec se ejecuta, se interrumpe y se reanuda donde se detuvo" width="860">
</p>

---

## ✨ ¿Qué es tackle?

**tackle** es un conjunto de siete skills que llevan un ticket de tu gestor hasta el código revisado:

| | Comando | Qué obtienes |
|---|---|---|
| 📋 | `/tackle:tickets` | Los **tickets asignados a ti**, con su estado en tackle y el siguiente comando a ejecutar. |
| 📝 | `/tackle:spec PROJ-1234` | Una **guía de implementación** apta para principiantes: el porqué de cada cambio, luego el código exacto antes/después, los tests, un plan de pruebas manuales y el mensaje de commit. Además, la rama del ticket. |
| 🔁 | `/tackle:rework PROJ-1234` | Para un ticket que QA ha devuelto: **primero reproduce el defecto** y luego escribe una guía para la corrección en la rama de la siguiente ronda (`-v2`, `-v3`…). |
| 🛠️ | `/tackle:impl PROJ-1234` | La guía **aplicada** paso a paso, compilada y probada. Nunca hace commit. |
| 🔍 | `/tackle:review 42` | Una **revisión de código** de una MR/PR o de una rama: cada hallazgo verificado, cada uno con un fragmento de corrección. Opcionalmente publicado como comentarios. |
| 📊 | `/tackle:analyse PROJ-1234` | Una **auditoría de implementación**: qué está hecho, qué falta, pirámide de tests, cronología, horas restantes. |
| 🛡️ | `/tackle:secaudit ./repo` | Una **auditoría de seguridad** frente a 155 controles (OWASP Top 10, API Top 10, ASVS, CWE) con una corrección y un test por cada fallo. |

Funciona con el modelo que use tu agente — Claude, GPT, Gemini o un modelo local — y resiste las limitaciones del mundo real: ventanas de contexto de solo 128k tokens, tickets largos con adjuntos, sesiones que se interrumpen y entornos de trabajo donde **ningún archivo de IA puede llegar nunca a un commit**.

### 🏠 También funciona con modelos locales con poco contexto

tackle funciona igual de bien con modelos de frontera que con modelos locales. Donde la mayoría de los flujos de trabajo con agentes necesitan la ventana enorme de un modelo de frontera, tackle también funciona bien con un **Qwen3-Coder de 128k tokens servido por vLLM**, un modelo que antes se quedaba a mitad de un ticket largo con *"Context limit reached"*. Todo en tackle está diseñado para que eso no ocurra:

| Problema con una ventana pequeña | Qué hace tackle |
|---|---|
| Las instrucciones por sí solas se comen la ventana | `spec` es un pequeño enrutador más un archivo por fase, que se carga solo cuando esa fase se ejecuta (unos 10–14k tokens a la vez en lugar de ~36k para la skill completa) |
| Un trabajo grande no cabe | Cada comando mide la ventana, estima el trabajo y lo reparte entre **subagentes nuevos dimensionados según la ventana**, o lo hace en una sola pasada cuando cabe |
| Una compactación borra lo que el modelo había aprendido | La investigación, los requisitos, los hallazgos y el progreso se **escriben en archivos a medida que se generan**; los pasos posteriores leen los archivos, no la memoria del modelo |
| La sesión se cae de todos modos | Vuelve a ejecutar el mismo comando: **se reanuda en el primer paso sin terminar** |
| Un callejón sin salida consume todo el presupuesto | Cada comprobación tiene un **límite** (p. ej. 5 llamadas a herramientas por hallazgo de revisión); lo que no se puede resolver se informa junto con el comando para resolverlo |
| Los logs de compilación y de tests inundan el contexto | La salida va a un archivo de log; solo se leen el código de salida y las líneas de error |

Las mismas skills escalan sin cambios: con un modelo de frontera de 1M tokens simplemente se ejecutan en una sola pasada. → [Local and small models](docs/guides/context-window.md)

### ¿Por qué tackle?

- 🏠 **Cualquier modelo, cualquier ventana.** Un modelo de frontera o uno local de 128k tokens: cada skill mide la ventana y, o bien trabaja en una sola pasada, o bien reparte el trabajo entre subagentes nuevos. Se acabó el *"Context limit reached"* a mitad de camino, y con un modelo de frontera de 1M simplemente se ejecuta en una sola pasada.
- 💾 **Todo es un archivo, así que todo se reanuda.** Cada fase escribe su resultado en la carpeta del ticket antes de que empiece la siguiente. Interrupción, compactación o caída: vuelve a ejecutar el mismo comando y continúa en el primer paso sin terminar.
- 🧾 **Código, no prosa.** Las guías muestran código real antes/después leído de tus archivos, y código de test real; nunca *"añade un campo a X"*. Un control de autoauditoría rechaza la guía que no lo haga.
- 🎯 **Trazable.** Los requisitos están numerados (`R1…Rn`, GIVEN/WHEN/THEN); cada paso de la guía y cada test indican cuál cubren con `Covers:`, y la auditoría falla si un requisito no tiene paso o no tiene test.
- 🔒 **Seguro por defecto.** Solo lectura sobre el gestor de tickets, Figma y la forja. Nunca hace commit ni push. Las revisiones publican comentarios solo cuando pasas `--post` y aceptas la vista previa.
- 🙈 **Ningún rastro de IA en tu repositorio.** Las carpetas de tickets viven fuera del repositorio (enlazadas con un symlink en el IDE), y un hook global de git rechaza cualquier commit que incluya un archivo de IA.
- 🤝 **Independiente del agente.** Markdown plano que no menciona ninguna herramienta propia de un asistente. Un único instalador lo integra en Claude Code, Codex, Gemini CLI, Cursor, opencode, Copilot CLI y [13 más](#-compatible-con).

---

## 🚀 Inicio rápido

**1. Descárgalo** — sirve cualquier carpeta permanente; `~/.local/share/tackle` es la convención:

```bash
git clone https://github.com/lionelkermesse/tackle.git ~/.local/share/tackle
```

**2. Instálalo** para los agentes de tu máquina — el instalador los detecta y te deja elegir:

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
> **¿Solo Claude Code?** Instálalo en un paso, sin clonar:
>
> ```text
> /plugin install tackle --marketplace lionelkermesse/tackle
> ```
>
> El clon y el instalador de arriba cubren además todos los demás agentes.

**3. Úsalo** — en Claude Code:

```text
/tackle:spec PROJ-1234
```

En otros agentes, invoca la skill `tackle-spec` como ese agente invoque las skills (`/tackle-spec PROJ-1234`, o *"usa tackle-spec para PROJ-1234"*).

La primera ejecución te pide las credenciales de tu gestor de tickets si faltan, las guarda en el perfil de tu shell y no vuelve a pedirlas. Para **actualizar** más adelante, usa `git pull`: todos los agentes ven el cambio sin reinstalar.

> [!TIP]
> ¿Usas un modelo local? Indícale a tackle su ventana real una vez — `--context=128k` — o deja que la lea de tu agente. Consulta [Local and small models](docs/guides/context-window.md).

---

## 🔄 El flujo de trabajo

```mermaid
flowchart LR
    T[("🎫 Ticket")] --> S["/tackle:spec"]
    S --> G["📄 implementation-guide.md<br/>+ rama"]
    G --> I["/tackle:impl"]
    I --> C["💻 cambios de código"]
    C --> R["/tackle:review"]
    R --> Y(["✅ tú haces el commit"])
    Q{{"QA lo devuelve"}} --> RW["/tackle:rework"]
    RW --> G
    C -. "¿en qué punto está?" .-> A["/tackle:analyse"]
```

Usa `analyse` cuando ya existe algo y necesitas saber en qué punto está, y `secaudit` para una auditoría de seguridad de todo un repositorio.

> [!IMPORTANT]
> `/tackle:review` es una **revisión de código** de una rama o de una MR/PR. `/tackle:rework` es para un **ticket** que QA ha devuelto: reproduce el defecto y escribe una guía nueva para la corrección. Son tareas distintas.

---

## 🧭 Comandos

### `/tackle:spec` — ticket → guía de implementación

```text
/tackle:spec PROJ-1234                      # detecta si es nuevo o rework a partir de los comentarios
/tackle:spec PROJ-1234 --lang=fr            # escribe la guía en francés
/tackle:spec PROJ-1234 --clarify            # primero hazme las preguntas abiertas principales
/tackle:spec PROJ-1234 --base-branch=develop
/tackle:spec PROJ-1234 --redo=guide         # conserva la investigación, reescribe la guía
```

Obtiene el ticket con sus comentarios, adjuntos (PDF, Word, Excel, capturas de pantalla), tickets vinculados y maquetas de Figma; inspecciona el código y la base de datos local; luego escribe una guía de 11 secciones: modelo mental · reproducción (rework) · preguntas abiertas · visión general con una matriz de cobertura de requisitos · pasos de backend · pasos de frontend · tests automatizados · datos semilla · plan de pruebas manuales · commit y PR · resolución de problemas. → [Referencia completa](docs/commands/spec.md)

### `/tackle:rework` — un ticket que ha vuelto

```text
/tackle:rework PROJ-1234
```

El mismo motor que `spec`, con el modo fijado en rework: el defecto se reproduce a partir de los pasos del tester (o en vivo, o se marca explícitamente como *no verificado*), el test de regresión va primero y la guía se crea en la rama de la siguiente ronda, de modo que la ronda anterior queda intacta. → [Referencia](docs/commands/rework.md)

### `/tackle:impl` — aplicar la guía

```text
/tackle:impl PROJ-1234
/tackle:impl PROJ-1234 --only=§5           # solo backend
```

Aplica cada paso, ejecuta las líneas de compilación y los tests, marca un checkpoint tras cada paso e informa de lo que te queda por hacer (pruebas manuales, datos semilla, preguntas abiertas). Si hay otra rama activa, trabaja en un **git worktree** en lugar de cambiar la tuya. → [Referencia](docs/commands/impl.md)

### `/tackle:review` — revisión de código

```text
/tackle:review 42                           # número de MR/PR (o su URL)
/tackle:review                              # la rama actual
/tackle:review 42 --lang=en,fr --depth=deep
/tackle:review 42 --post                    # además publica los hallazgos, lote a lote, tras una vista previa
/tackle:review 42 --post-from=latest        # publica un archivo de revisión existente, sin nueva revisión
/tackle:review 42 --verify                  # ¿se corrigieron los hallazgos? ¿alguna regresión?
```

Revisa unidad por unidad y escribe cada hallazgo en `review-MR42-<pass>.en.md` **en cuanto se verifica**: el archivo crece mientras lo miras. Cada comprobación tiene un límite, así que un hallazgo dudoso no puede bloquear la ejecución. Cada nueva ejecución es una pasada numerada nueva; los hallazgos de la pasada anterior se vuelven a comprobar primero. → [Referencia](docs/commands/review.md)

### `/tackle:analyse` — auditoría de implementación

```text
/tackle:analyse PROJ-1234 --levels=unit,it,ui
```

Destila la especificación en elementos verificables, ejecuta la pirámide de tests, recorre la interfaz en vivo, reconstruye la cronología de estados del ticket y estima las horas restantes, además de las preguntas para el PO/BA. → [Referencia](docs/commands/analyse.md)

### `/tackle:secaudit` — auditoría de seguridad

```text
/tackle:secaudit https://github.com/acme/shop.git -b main
/tackle:secaudit ./shop --live              # además sondea una instancia que se ejecuta en local
/tackle:secaudit ./shop --verify            # vuelve a comprobar si los hallazgos están corregidos
```

Cualquier stack (Java/Kotlin, Node/TypeScript, Python, .NET, Go, Ruby, PHP; React, Angular, Vue, Svelte), cualquier proveedor de identidad OAuth/OIDC. Cada hallazgo incluye el ataque que permite, una corrección antes/después, un test de regresión y una comprobación ejecutable. → [Referencia](docs/commands/secaudit.md)

---

## 🧩 Compatible con

<table>
<tr><td valign="top" width="50%">

**Agentes de IA** — un único instalador, detección automática

| Agente | Instalado como |
|---|---|
| Claude Code | plugin nativo (`/tackle:spec`) |
| Codex CLI · Gemini CLI · Antigravity | skills `tackle-*` |
| Cursor · Windsurf · Roo Code | skills `tackle-*` |
| opencode · Crush · Goose · Amp | skills `tackle-*` |
| GitHub Copilot CLI · JetBrains Junie | skills `tackle-*` |
| Qwen Code · Kiro · Factory Droid | skills `tackle-*` |
| Devin (terminal) · Mistral Vibe | skills `tackle-*` |
| Cualquiera que lea `~/.agents/skills` | Cline, Warp, Zed, Pi… |

</td><td valign="top" width="50%">

**Gestores de tickets** — solo lectura

| Gestor | Acceso |
|---|---|
| Jira | Cloud y Data Center |
| GitHub Issues | mediante `gh` |
| GitLab Issues | mediante `glab` |
| Azure DevOps Boards | PAT |
| Linear | GraphQL, solo consultas |
| ClickUp | token de API |
| YouTrack | token |
| Archivo local / texto pegado | `--tracker=local` |

**Además:** Figma (maquetas) · MR/PR de GitHub y GitLab · OpenSpec y Spec Kit (opcional).

</td></tr>
</table>

Linux, macOS y WSL. Windows nativo no está soportado.

---

## ⚙️ Cómo funciona

### Todo es un archivo

Una carpeta por **ronda** de ticket, fuera del repositorio, enlazada con un symlink en tu IDE en `<repo>/.idea/tackle/<folder>`:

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

Eso es lo que hace que cada ejecución sea **reanudable**: una fase solo está terminada cuando su archivo existe y supera su comprobación. Un nuevo comentario en el ticket actualiza solo los requisitos a los que afecta y reescribe solo las partes de la guía que los cubren. Rellena una línea `Answer:` en `questions.md`, vuelve a ejecutar y solo cambian las partes afectadas.

### Consciente de la ventana de contexto

```mermaid
flowchart LR
    W["medir la ventana W<br/>--context → agente → env → 128k"] --> E["estimar el trabajo E"]
    E --> D{"¿cabe en el 60 % de W?"}
    D -- sí --> IN["una sola pasada, inline"]
    D -- "no, hay subagentes disponibles" --> DL["subagentes nuevos,<br/>lotes dimensionados según W"]
    D -- "sin subagentes" --> CP["inline con checkpoints:<br/>se detiene en ~70 %, al relanzar se reanuda"]
```

El orquestador conserva solo el checkpoint y las respuestas de cinco líneas de los workers; los workers leen archivos, nunca la memoria del orquestador. Detalles: [references/context-budget.md](references/context-budget.md).

### Seguridad

| Ámbito | Regla |
|---|---|
| Gestor de tickets, Figma, forja | **solo lectura** — HTTP GET (Linear: solo consultas GraphQL) |
| Tu historial de git | tackle nunca hace commit, push, force-push ni rebase de una rama publicada |
| Tu checkout | nunca se cambia: otra rama se gestiona en un git worktree |
| Publicación de revisiones | solo con `--post` / `--post-from`, solo comentarios, tras confirmar la vista previa exacta |
| Archivos de IA | se mantienen fuera del repositorio; un hook global de pre-commit rechaza los commits que los incluyan |
| Base de datos | se pueden arrancar contenedores; los volúmenes y los datos nunca se borran |

---

## 🔧 Configuración

| Variable | Propósito |
|---|---|
| `TICKET_DIR` | Dónde viven las carpetas de tickets (por defecto `~/Documents/tickets`) |
| `TACKLE_TRACKER` | Gestor de tickets por defecto cuando la referencia no lo indica (`jira`, `github`…) |
| Credenciales del gestor | p. ej. `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN`, un `gh` / `glab` con sesión iniciada, `LINEAR_API_KEY`… — se piden en el primer uso. [Todos los gestores](docs/guides/trackers.md) |
| `FIGMA_PAT`, `FIGMA_FILE_<PROJECT>` | Opcional: maquetas de diseño en la guía |

| Flag común | Comandos | Significado |
|---|---|---|
| `--lang=<code>` | spec, rework, review, analyse | Idioma de los documentos (`review` acepta una lista: `en,fr`) |
| `--context=<tokens>` | todos | Sustituye la ventana medida (`128k`, `1m`) |
| `--ticket-dir=<path>` | todos | Almacén de tickets para esta ejecución |
| `--tracker=<id>` | spec, rework, analyse | Fuerza el gestor de tickets |
| `--base-branch=<branch>` | spec, rework, analyse | Rama base en lugar de la detectada |
| `--spec[=openspec\|speckit]` | spec, rework, analyse | Escribe también los artefactos de OpenSpec / Spec Kit |
| `--restart`, `--redo=<phase>` | spec, rework | Ignora el checkpoint / rehace a partir de una fase |

Todos los flags de todos los comandos: [docs/reference/flags.md](docs/reference/flags.md).

---

## 🧱 Junto a OpenSpec y Spec Kit

tackle toma ideas de las herramientas guiadas por especificaciones — estado guardado en archivos, requisitos numerados con escenarios GIVEN/WHEN/THEN, un paso de clarificación — y añade lo que necesita un equipo que trabaja a partir de tickets: el ticket del gestor como punto de partida (comentarios, adjuntos, tickets vinculados), código real antes/después en la guía, revisión de código y auditorías, y un presupuesto estricto para ventanas de contexto pequeñas.

Si tu repositorio ya usa [OpenSpec](https://github.com/Fission-AI/OpenSpec) o [Spec Kit](https://github.com/github/spec-kit), pasa `--spec=openspec` o `--spec=speckit`: tackle escribe también la carpeta del cambio o de la feature en el formato propio de esa herramienta, validada con su propia CLI, y nunca ejecuta por ti sus comandos de apply o implement.

---

## ❓ Preguntas frecuentes

<details>
<summary><b>¿tackle modifica mi código?</b></summary>

Solo `/tackle:impl` lo hace, y únicamente lo que indica la guía. Nunca hace stage, commit ni push: tú revisas el diff y haces el commit. Todos los demás comandos son de solo lectura sobre tu código fuente.
</details>

<details>
<summary><b>Mi modelo local se topa una y otra vez con "Context limit reached". ¿Me ayudará tackle?</b></summary>

Sí. Pasa `--context=128k` (o deja que tackle lea la ventana de tu agente): los trabajos largos se reparten entre subagentes o se guardan con checkpoints. Si aun así una ejecución se detiene, vuelve a lanzar el mismo comando y se reanuda. Consulta [Local and small models](docs/guides/context-window.md).
</details>

<details>
<summary><b>¿Puede publicar en mi merge request sin preguntar?</b></summary>

No. Publicar requiere `--post` o `--post-from` en la línea de comandos **y** tu confirmación de la vista previa exacta, lote a lote. Solo publica comentarios: nunca una aprobación, una etiqueta, un hilo resuelto ni un merge.
</details>

<details>
<summary><b>¿Acabarán archivos de IA en mi repositorio?</b></summary>

No. Las carpetas de tickets viven fuera del repositorio y solo se enlazan con un symlink bajo una ruta ignorada. `/tackle:spec` instala una protección global de pre-commit que rechaza cualquier commit que incluya `.claude/`, `CLAUDE.md`, `AGENTS.md`, `openspec/`, `.idea/tackle/` y rutas similares.
</details>

<details>
<summary><b>¿En qué idioma se escriben las guías?</b></summary>

En inglés por defecto; en cualquier idioma con `--lang` (`--lang=fr`, `--lang=de`…). El código, las rutas, los comandos y los mensajes de commit nunca se traducen.
</details>

<details>
<summary><b>¿Cómo actualizo o desinstalo?</b></summary>

Actualizar: `git pull` en la carpeta de tackle. Desinstalar: `./install.sh --uninstall` — los archivos reales se quedan donde están.
</details>

Más información en la [documentación](https://lionelkermesse.github.io/tackle/).

---

## 📚 Documentación

| Página | Qué cubre |
|---|---|
| [Getting started](docs/getting-started.md) | Instalación, primer ticket, primera revisión |
| [Commands](docs/commands/index.md) | Una página por comando, todos los flags, ejemplos completos |
| [Local and small models](docs/guides/context-window.md) | Usar tackle con un modelo local de 128k |
| [Resume and checkpoints](docs/guides/resume.md) | Qué se guarda y dónde, y cómo continúa una ejecución |
| [Trackers and credentials](docs/guides/trackers.md) | Configurar Jira, GitHub, GitLab, Linear… |
| [Safety model](docs/guides/safety.md) | Qué tocará tackle y qué no |
| [Flags](docs/reference/flags.md) · [Project layout](docs/reference/layout.md) | Todos los flags · todos los archivos de este repositorio |

> Nota: la documentación detallada solo está disponible en inglés.

## 🤝 Contribuir

Las issues y las pull requests son bienvenidas; lee primero [CONTRIBUTING.md](CONTRIBUTING.md): las skills son Markdown plano y unas pocas reglas hacen que funcionen en todos los agentes.

## 📜 Licencia

[MIT](LICENSE) — úsalo, modifícalo, publícalo.

## ⭐ Historial de estrellas

<a href="https://star-history.com/#lionelkermesse/tackle&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date" width="600">
  </picture>
</a>

<p align="center"><sub>Si tackle te ahorra tiempo, una ⭐ ayuda a que otros lo encuentren.</sub></p>
