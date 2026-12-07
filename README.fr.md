<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="tackle" width="420">
  </picture>
</p>

<p align="center">
  <b>Du ticket au code fusionné — avec n'importe quel agent de code IA, même un modèle local avec une fenêtre de contexte de 128k.</b><br>
  Transformez un ticket de votre outil de suivi en guide d'implémentation pas à pas, appliquez-le, relisez la modification et auditez-la.<br>
  Des skills en Markdown brut. Reprise possible à tout moment. Lecture seule sur votre outil de suivi. Rien de lié à l'IA n'atteint jamais votre historique git.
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
  <a href="README.md">English</a> · <b>Français</b> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="#-démarrage-rapide">Démarrage rapide</a> ·
  <a href="#-commandes">Commandes</a> ·
  <a href="#%EF%B8%8F-fonctionnement">Fonctionnement</a> ·
  <a href="#-fonctionne-aussi-avec-les-modèles-locaux-à-petit-contexte">Modèles locaux</a> ·
  <a href="https://lionelkermesse.github.io/tackle/">Documentation</a> ·
  <a href="CHANGELOG.md">Journal des modifications</a> ·
  <a href="#-faq">FAQ</a>
</p>

<p align="center">
  <img src="assets/demo.svg" alt="Exemple de session : /tackle:spec s'exécute, est interrompu, puis reprend là où il s'était arrêté" width="860">
</p>

---

## ✨ Qu'est-ce que tackle ?

**tackle** est un ensemble de sept skills qui mènent un ticket de votre outil de suivi jusqu'au code relu :

| | Commande | Ce que vous obtenez |
|---|---|---|
| 📋 | `/tackle:tickets` | Les **tickets qui vous sont assignés**, avec leur avancement dans tackle et la commande à lancer ensuite. |
| 📝 | `/tackle:spec PROJ-1234` | Un **guide d'implémentation** accessible aux débutants : la raison de chaque modification, puis le code exact avant/après, les tests, un plan de test manuel et le message de commit. Plus la branche du ticket. |
| 🔁 | `/tackle:rework PROJ-1234` | Pour un ticket renvoyé par la QA : **reproduire d'abord le défaut**, puis un guide pour le correctif sur la branche du tour suivant (`-v2`, `-v3`…). |
| 🛠️ | `/tackle:impl PROJ-1234` | Le guide **appliqué** étape par étape, compilé et testé. Ne commite jamais. |
| 🔍 | `/tackle:review 42` | Une **revue de code** d'une MR/PR ou d'une branche : chaque constat vérifié, chacun avec un extrait de correctif. Publication en commentaires en option. |
| 📊 | `/tackle:analyse PROJ-1234` | Un **audit d'implémentation** : ce qui est fait, ce qui manque, pyramide de tests, chronologie, heures restantes. |
| 🛡️ | `/tackle:secaudit ./repo` | Un **audit de sécurité** sur 155 contrôles (OWASP Top 10, API Top 10, ASVS, CWE) avec un correctif et un test par faille. |

Il fonctionne avec le modèle de votre agent, quel qu'il soit — Claude, GPT, Gemini ou un modèle local — et tient face aux contraintes du terrain : fenêtres de contexte de seulement 128k tokens, longs tickets avec pièces jointes, sessions qui s'interrompent, et environnements de travail où **aucun fichier lié à l'IA ne doit jamais être commité**.

### 🏠 Fonctionne aussi avec les modèles locaux à petit contexte

tackle fonctionne aussi bien avec les modèles de pointe qu'avec les modèles locaux. Là où la plupart des flux de travail à base d'agents exigent l'immense fenêtre d'un modèle de pointe, tackle tourne aussi très bien sur un **Qwen3-Coder de 128k tokens servi par vLLM** — un modèle qui s'arrêtait net à mi-chemin d'un long ticket avec *« Context limit reached »*. Tout dans tackle est pensé pour que cela n'arrive pas :

| Problème avec une petite fenêtre | Ce que fait tackle |
|---|---|
| Les instructions à elles seules saturent la fenêtre | `spec` est un petit routeur plus un fichier par phase, chargé uniquement quand cette phase s'exécute (environ 10 à 14k tokens à la fois au lieu d'environ 36k pour la skill entière) |
| Une grosse tâche ne tient pas d'un bloc | Chaque commande mesure la fenêtre, estime le travail et le répartit entre des **sous-agents neufs dimensionnés selon la fenêtre** — ou travaille en une seule passe quand tout tient |
| Une compaction efface ce que le modèle avait appris | Recherches, exigences, constats et avancement sont **écrits dans des fichiers au fur et à mesure** ; les étapes suivantes lisent les fichiers, pas la mémoire du modèle |
| La session meurt malgré tout | Relancez la même commande : elle **reprend à la première étape inachevée** |
| Une fausse piste engloutit tout le budget | Chaque vérification est **plafonnée** (p. ex. 5 appels d'outils par constat de revue) ; ce qui ne peut être tranché est signalé avec la commande permettant de le trancher |
| Les journaux de build et de test inondent le contexte | La sortie part dans un fichier journal ; seuls le code de sortie et les lignes d'erreur sont lus |

Les mêmes skills passent à l'échelle sans modification : sur un modèle de pointe de 1M tokens, elles s'exécutent simplement en une seule passe. → [Modèles locaux et petits modèles](docs/guides/context-window.md)

### Pourquoi tackle ?

- 🏠 **N'importe quel modèle, n'importe quelle fenêtre.** Un modèle de pointe ou un modèle local de 128k tokens : chaque skill mesure la fenêtre et travaille soit en une seule passe, soit en répartissant le travail entre des sous-agents neufs. Fini les *« Context limit reached »* à mi-parcours — et sur un modèle de pointe de 1M, tout s'exécute simplement en une seule passe.
- 💾 **Tout est fichier, donc tout reprend.** Chaque phase écrit son résultat dans le dossier du ticket avant que la suivante ne commence. Interruption, compaction ou plantage — relancez la même commande et elle reprend à la première étape inachevée.
- 🧾 **Du code, pas de la prose.** Les guides montrent du vrai code avant/après lu dans vos fichiers, et du vrai code de test — jamais *« ajouter un champ à X »*. Une auto-vérification rejette tout guide qui ne le fait pas.
- 🎯 **Traçable.** Les exigences sont numérotées (`R1…Rn`, GIVEN/WHEN/THEN) ; chaque étape du guide et chaque test indique laquelle il couvre (`Covers:`), et l'audit échoue si une exigence n'a ni étape ni test.
- 🔒 **Sûr par défaut.** Lecture seule sur l'outil de suivi, Figma et la forge. Ne commite jamais, ne pousse jamais. Les revues ne publient de commentaires que si vous passez `--post` et validez l'aperçu.
- 🙈 **Aucune trace d'IA dans votre dépôt.** Les dossiers de tickets vivent hors du dépôt (reliés à l'IDE par un lien symbolique), et un hook git global refuse tout commit qui indexe un fichier lié à l'IA.
- 🤝 **Indépendant de l'agent.** Du Markdown brut qui ne nomme aucun outil propre à un assistant. Un seul installateur le branche dans Claude Code, Codex, Gemini CLI, Cursor, opencode, Copilot CLI et [13 autres](#-compatible-avec).

---

## 🚀 Démarrage rapide

**1. Récupérez-le** — n'importe quel dossier permanent convient ; `~/.local/share/tackle` est la convention :

```bash
git clone https://github.com/lionelkermesse/tackle.git ~/.local/share/tackle
```

**2. Installez-le** pour les agents présents sur votre machine — l'installateur les détecte et vous laisse choisir :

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
> **Seulement Claude Code ?** Installez-le en une étape, sans cloner :
>
> ```text
> /plugin install tackle --marketplace lionelkermesse/tackle
> ```
>
> Le clone et l’installeur ci-dessus couvrent aussi tous les autres agents.

**3. Utilisez-le** — dans Claude Code :

```text
/tackle:spec PROJ-1234
```

Dans les autres agents, appelez la skill `tackle-spec` comme cet agent appelle ses skills (`/tackle-spec PROJ-1234`, ou *« utilise tackle-spec pour PROJ-1234 »*).

Le premier lancement demande vos identifiants d'outil de suivi s'ils manquent, les conserve dans votre profil shell et ne les redemande jamais. **Mettez à jour** plus tard avec `git pull` — chaque agent voit le changement sans réinstallation.

> [!TIP]
> Vous utilisez un modèle local ? Indiquez une fois à tackle sa fenêtre réelle — `--context=128k` — ou laissez-le la lire depuis votre agent. Voir [Modèles locaux et petits modèles](docs/guides/context-window.md).

---

## 🔄 Le flux de travail

```mermaid
flowchart LR
    T[("🎫 Ticket")] --> S["/tackle:spec"]
    S --> G["📄 implementation-guide.md<br/>+ branche"]
    G --> I["/tackle:impl"]
    I --> C["💻 modifications du code"]
    C --> R["/tackle:review"]
    R --> Y(["✅ vous commitez"])
    Q{{"La QA le renvoie"}} --> RW["/tackle:rework"]
    RW --> G
    C -. "où en est-on ?" .-> A["/tackle:analyse"]
```

Utilisez `analyse` quand quelque chose existe déjà et que vous devez savoir où il en est, et `secaudit` pour l'audit de sécurité d'un dépôt entier.

> [!IMPORTANT]
> `/tackle:review` est une **revue de code** d'une branche ou d'une MR/PR. `/tackle:rework` concerne un **ticket** renvoyé par la QA : il reproduit le défaut et écrit un nouveau guide pour le correctif. Ce sont deux tâches différentes.

---

## 🧭 Commandes

### `/tackle:spec` — ticket → guide d'implémentation

```text
/tackle:spec PROJ-1234                      # détecte nouveau ou rework d'après les commentaires
/tackle:spec PROJ-1234 --lang=fr            # écrit le guide en français
/tackle:spec PROJ-1234 --clarify            # me pose d'abord les principales questions ouvertes
/tackle:spec PROJ-1234 --base-branch=develop
/tackle:spec PROJ-1234 --redo=guide         # garde la recherche, réécrit le guide
```

Récupère le ticket avec ses commentaires, ses pièces jointes (PDF, Word, Excel, captures d'écran), les tickets liés et les maquettes Figma ; inspecte le code et la base de données locale ; puis écrit un guide en 11 sections : modèle mental · reproduction (rework) · questions ouvertes · vue d'ensemble avec matrice de couverture des exigences · étapes backend · étapes frontend · tests automatisés · données d'amorçage · plan de test manuel · commit et PR · dépannage. → [Référence complète](docs/commands/spec.md)

### `/tackle:rework` — un ticket qui revient

```text
/tackle:rework PROJ-1234
```

Même moteur que `spec`, en mode rework imposé : le défaut est reproduit à partir des étapes du testeur (ou en direct, ou explicitement marqué *non vérifié*), le test de non-régression vient en premier, et le guide atterrit sur la branche du tour suivant pour que le tour précédent reste intact. → [Référence](docs/commands/rework.md)

### `/tackle:impl` — appliquer le guide

```text
/tackle:impl PROJ-1234
/tackle:impl PROJ-1234 --only=§5           # backend uniquement
```

Applique chaque étape, exécute les lignes de build et les tests, coche un point de reprise après chaque étape, et indique ce qu'il vous reste à faire (tests manuels, données d'amorçage, questions ouvertes). Si une autre branche est extraite, il travaille dans un **worktree git** au lieu de changer la vôtre. → [Référence](docs/commands/impl.md)

### `/tackle:review` — revue de code

```text
/tackle:review 42                           # numéro de MR/PR (ou son URL)
/tackle:review                              # la branche courante
/tackle:review 42 --lang=en,fr --depth=deep
/tackle:review 42 --post                    # publie aussi les constats, lot par lot, après un aperçu
/tackle:review 42 --post-from=latest        # publie un fichier de revue existant, sans nouvelle revue
/tackle:review 42 --verify                  # les remarques sont-elles corrigées ? une régression ?
```

Relit unité par unité et écrit chaque constat dans `review-MR42-<pass>.en.md` **dès qu'il est vérifié** — le fichier grandit sous vos yeux. Chaque vérification est plafonnée, si bien qu'un constat douteux ne peut pas bloquer l'exécution. Chaque relance est une nouvelle passe numérotée ; les constats de la passe précédente sont revérifiés en premier. → [Référence](docs/commands/review.md)

### `/tackle:analyse` — audit d'implémentation

```text
/tackle:analyse PROJ-1234 --levels=unit,it,ui
```

Distille la spécification en éléments vérifiables, exécute la pyramide de tests, parcourt l'interface en direct, reconstitue la chronologie des statuts du ticket, et estime les heures restantes ainsi que les questions pour le PO/BA. → [Référence](docs/commands/analyse.md)

### `/tackle:secaudit` — audit de sécurité

```text
/tackle:secaudit https://github.com/acme/shop.git -b main
/tackle:secaudit ./shop --live              # sonde aussi une instance qui tourne en local
/tackle:secaudit ./shop --verify            # revérifie si les constats sont corrigés
```

N'importe quelle pile technique (Java/Kotlin, Node/TypeScript, Python, .NET, Go, Ruby, PHP ; React, Angular, Vue, Svelte), n'importe quel fournisseur d'identité OAuth/OIDC. Chaque constat reçoit l'attaque qu'il permet, un correctif avant/après, un test de non-régression et une vérification exécutable. → [Référence](docs/commands/secaudit.md)

---

## 🧩 Compatible avec

<table>
<tr><td valign="top" width="50%">

**Agents IA** — un seul installateur, détection automatique

| Agent | Installé sous forme de |
|---|---|
| Claude Code | plugin natif (`/tackle:spec`) |
| Codex CLI · Gemini CLI · Antigravity | skills `tackle-*` |
| Cursor · Windsurf · Roo Code | skills `tackle-*` |
| opencode · Crush · Goose · Amp | skills `tackle-*` |
| GitHub Copilot CLI · JetBrains Junie | skills `tackle-*` |
| Qwen Code · Kiro · Factory Droid | skills `tackle-*` |
| Devin (terminal) · Mistral Vibe | skills `tackle-*` |
| Tout ce qui lit `~/.agents/skills` | Cline, Warp, Zed, Pi… |

</td><td valign="top" width="50%">

**Outils de suivi de tickets** — lecture seule

| Outil | Accès |
|---|---|
| Jira | Cloud et Data Center |
| GitHub Issues | via `gh` |
| GitLab Issues | via `glab` |
| Azure DevOps Boards | PAT |
| Linear | GraphQL, requêtes uniquement |
| ClickUp | jeton d'API |
| YouTrack | jeton |
| Fichier local / texte collé | `--tracker=local` |

**Également :** Figma (maquettes) · MR/PR GitHub et GitLab · OpenSpec et Spec Kit (facultatif).

</td></tr>
</table>

Linux, macOS et WSL. Windows natif n'est pas pris en charge.

---

## ⚙️ Fonctionnement

### Tout est fichier

Un dossier par **tour** de ticket, hors du dépôt, relié à votre IDE par un lien symbolique dans `<repo>/.idea/tackle/<folder>` :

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

C'est ce qui rend chaque exécution **reprenable** : une phase n'est terminée que lorsque son fichier existe et passe sa vérification. Un nouveau commentaire sur le ticket ne met à jour que les exigences qu'il concerne et ne réécrit que les parties du guide qui les couvrent. Remplissez une ligne `Answer:` dans `questions.md`, relancez, et seules les parties concernées changent.

### Conscient de la fenêtre de contexte

```mermaid
flowchart LR
    W["mesure la fenêtre W<br/>--context → agent → env → 128k"] --> E["estime le travail E"]
    E --> D{"tient dans 60 % de W ?"}
    D -- oui --> IN["une passe, en ligne"]
    D -- "non, sous-agents disponibles" --> DL["sous-agents neufs,<br/>lots dimensionnés selon W"]
    D -- "pas de sous-agents" --> CP["en ligne avec points de reprise :<br/>arrêt vers 70 %, la relance reprend"]
```

L'orchestrateur ne conserve que le point de reprise et les réponses de cinq lignes des exécutants ; les exécutants lisent des fichiers, jamais la mémoire de l'orchestrateur. Détails : [references/context-budget.md](references/context-budget.md).

### Sécurité

| Domaine | Règle |
|---|---|
| Outil de suivi, Figma, forge | **lecture seule** — HTTP GET (Linear : requêtes GraphQL uniquement) |
| Votre historique git | tackle ne commite, ne pousse, ne force-pousse ni ne rebase jamais une branche publiée |
| Votre copie de travail | jamais changée de branche : une autre branche est traitée dans un worktree git |
| Publication des revues | uniquement avec `--post` / `--post-from`, commentaires seulement, après confirmation de l'aperçu exact |
| Fichiers liés à l'IA | conservés hors du dépôt ; un hook pre-commit global refuse les commits qui les indexent |
| Base de données | des conteneurs peuvent être démarrés ; les volumes et les données ne sont jamais supprimés |

---

## 🔧 Configuration

| Variable | Rôle |
|---|---|
| `TICKET_DIR` | Emplacement des dossiers de tickets (par défaut `~/Documents/tickets`) |
| `TACKLE_TRACKER` | Outil de suivi par défaut quand la référence ne le précise pas (`jira`, `github`…) |
| Identifiants de l'outil de suivi | p. ex. `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN`, un `gh` / `glab` connecté, `LINEAR_API_KEY`… — demandés à la première utilisation. [Tous les outils de suivi](docs/guides/trackers.md) |
| `FIGMA_PAT`, `FIGMA_FILE_<PROJECT>` | Facultatif : maquettes dans le guide |

| Option courante | Commandes | Signification |
|---|---|---|
| `--lang=<code>` | spec, rework, review, analyse | Langue des documents (`review` accepte une liste : `en,fr`) |
| `--context=<tokens>` | toutes | Remplace la fenêtre mesurée (`128k`, `1m`) |
| `--ticket-dir=<path>` | toutes | Dossier des tickets pour cette exécution |
| `--tracker=<id>` | spec, rework, analyse | Impose l'outil de suivi |
| `--base-branch=<branch>` | spec, rework, analyse | Branche de base au lieu de la détection |
| `--spec[=openspec\|speckit]` | spec, rework, analyse | Écrit aussi les artefacts OpenSpec / Spec Kit |
| `--restart`, `--redo=<phase>` | spec, rework | Ignore le point de reprise / refait à partir d'une phase |

Toutes les options de toutes les commandes : [docs/reference/flags.md](docs/reference/flags.md).

---

## 🧱 Compatible avec OpenSpec et Spec Kit

tackle reprend des idées des outils pilotés par la spécification — état conservé dans des fichiers, exigences numérotées avec scénarios GIVEN/WHEN/THEN, étape de clarification — et y ajoute ce dont une équipe pilotée par les tickets a besoin : le ticket de l'outil de suivi comme point de départ (commentaires, pièces jointes, tickets liés), du vrai code avant/après dans le guide, la revue de code et les audits, et un budget strict pour les petites fenêtres de contexte.

Si votre dépôt utilise déjà [OpenSpec](https://github.com/Fission-AI/OpenSpec) ou [Spec Kit](https://github.com/github/spec-kit), passez `--spec=openspec` ou `--spec=speckit` : tackle écrit aussi le dossier de changement ou de fonctionnalité dans le format propre à cet outil, validé avec sa propre CLI, et ne lance jamais ses commandes apply ou implement à votre place.

---

## ❓ FAQ

<details>
<summary><b>tackle modifie-t-il mon code ?</b></summary>

Seul `/tackle:impl` le fait, et uniquement ce que dit le guide. Il n'indexe, ne commite et ne pousse jamais — c'est vous qui relisez le diff et commitez. Toutes les autres commandes sont en lecture seule sur votre code source.
</details>

<details>
<summary><b>Mon modèle local tombe sans cesse sur « Context limit reached ». tackle peut-il m'aider ?</b></summary>

Oui. Passez `--context=128k` (ou laissez tackle lire la fenêtre de votre agent) : les longues tâches sont réparties entre des sous-agents ou découpées avec des points de reprise. Si une exécution s'arrête malgré tout, relancez la même commande et elle reprend. Voir [Modèles locaux et petits modèles](docs/guides/context-window.md).
</details>

<details>
<summary><b>Peut-il publier sur ma merge request sans demander ?</b></summary>

Non. La publication exige `--post` ou `--post-from` sur la ligne de commande **et** votre accord sur l'aperçu exact, lot par lot. Il ne publie que des commentaires — jamais une approbation, un label, un fil résolu ou une fusion.
</details>

<details>
<summary><b>Des fichiers liés à l'IA vont-ils se retrouver dans mon dépôt ?</b></summary>

Non. Les dossiers de tickets vivent hors du dépôt et ne sont reliés que par un lien symbolique sous un chemin ignoré. `/tackle:spec` installe une protection pre-commit globale qui refuse tout commit indexant `.claude/`, `CLAUDE.md`, `AGENTS.md`, `openspec/`, `.idea/tackle/` et autres chemins similaires.
</details>

<details>
<summary><b>Dans quelle langue les guides sont-ils écrits ?</b></summary>

En anglais par défaut ; dans n'importe quelle langue avec `--lang` (`--lang=fr`, `--lang=de`…). Le code, les chemins, les commandes et les messages de commit ne sont jamais traduits.
</details>

<details>
<summary><b>Comment mettre à jour ou désinstaller ?</b></summary>

Mise à jour : `git pull` dans le dossier de tackle. Désinstallation : `./install.sh --uninstall` — les vrais fichiers restent où ils sont.
</details>

Plus d'informations dans la [documentation](https://lionelkermesse.github.io/tackle/).

---

## 📚 Documentation

| Page | Contenu |
|---|---|
| [Prise en main](docs/getting-started.md) | Installation, premier ticket, première revue |
| [Commandes](docs/commands/index.md) | Une page par commande, chaque option, exemples commentés |
| [Modèles locaux et petits modèles](docs/guides/context-window.md) | Faire tourner tackle sur un modèle local de 128k |
| [Reprise et points de reprise](docs/guides/resume.md) | Ce qui est enregistré et où, et comment une exécution reprend |
| [Outils de suivi et identifiants](docs/guides/trackers.md) | Configurer Jira, GitHub, GitLab, Linear… |
| [Modèle de sécurité](docs/guides/safety.md) | Ce que tackle touche et ne touche pas |
| [Options](docs/reference/flags.md) · [Organisation du projet](docs/reference/layout.md) | Chaque option · chaque fichier de ce dépôt |

> [!NOTE]
> La documentation détaillée est rédigée en anglais.

## 🤝 Contribuer

Les tickets et les pull requests sont les bienvenus — lisez d'abord [CONTRIBUTING.md](CONTRIBUTING.md) : les skills sont du Markdown brut, et quelques règles garantissent qu'elles fonctionnent avec tous les agents.

## 📜 Licence

[MIT](LICENSE) — utilisez-le, modifiez-le, diffusez-le.

## ⭐ Historique des étoiles

<a href="https://star-history.com/#lionelkermesse/tackle&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date" width="600">
  </picture>
</a>

<p align="center"><sub>Si tackle vous fait gagner du temps, une ⭐ aide d'autres personnes à le découvrir.</sub></p>
