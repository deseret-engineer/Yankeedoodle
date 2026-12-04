# Yankee Doodle

A Claude Code plugin that makes Claude write **American English** instead of British: *color* not *colour*, *organize* not *organise*, *the team is* not *the team are*. It also comes with an **audit** that sends an agent through a codebase to convert British spellings to American ones without breaking anything. <!-- yankeedoodle: ignore -->

## Install

In Claude Code:

```
/plugin marketplace add deseret-engineer/Yankeedoodle
/plugin install yankeedoodle@yankeedoodle
```

Or from a terminal:

```bash
claude plugin marketplace add deseret-engineer/Yankeedoodle
claude plugin install yankeedoodle@yankeedoodle
```

## Use

| Command | What it does |
|---|---|
| *(nothing)* | Once installed it's always on. Every session, and every subagent Claude launches, starts with a short note telling Claude to write American English. The note is added again after the conversation is compacted. |
| `/yankeedoodle` | Loads the full rules: spelling tables, grammar, vocabulary, and what to leave alone. Claude also loads them on its own when it's writing a lot of text. |
| `/yankeedoodle <file>` | Converts one file or a piece of text to American English. |
| `/yankeedoodle audit [lite\|full] [path]` | Sends a Sonnet subagent to convert the codebase at `path` (default: the current directory) to American English, then reports back. See [audit modes](#audit-modes). |

If another skill or command is also named `yankeedoodle`, use the full name: `/yankeedoodle:yankeedoodle`.

When Claude edits existing code, it writes its own new text in American English. It doesn't rewrite British spellings on lines it wasn't changing, and it calls existing functions by their real names, so diffs stay clean. Converting what's already there is the audit's job.

To turn off the always-on note, set `YANKEEDOODLE_REMINDER=off` in your environment (or in `env` in Claude Code's `settings.json`). `/yankeedoodle` still works.

### Audit modes

| Mode | Command | Changes | Leaves alone |
|---|---|---|---|
| **lite** | `/yankeedoodle audit lite` | Comments, docstrings and documents. Nothing the program runs. Cheapest: no Opus. | Every string, name, key, data file, and code block in docs. |
| **default** | `/yankeedoodle audit` | Everything lite does, plus messages people read (logs, errors, UI) and internal names. Public names keep working through deprecated aliases. | Stored or external contracts (config keys, file formats, database columns, env vars, CLI flags): reported for you to decide. |
| **full** | `/yankeedoodle audit full` | Everything this repo owns, down to large changes, each made backward-compatible where possible. Config keys read both spellings, database columns get a migration, moved modules leave a shim, and flags and env vars keep their old names as aliases. Docs, tests and the changelog are updated, and breaking changes are listed. Needs git. | Only what the repo doesn't own: the language and its standard library, third-party code, formats outside systems read, proper nouns, quotations, license text. |

Every mode leaves its changes uncommitted for you to review.

### What the audit does

1. Runs the project's tests once to record a baseline.
2. Scans for British spellings, including inside `camelCase`, `snake_case` and `SCREAMING_CASE` names.
3. Sorts every hit into one of three groups:
   - **Text** (comments, docs, messages, UI copy): fixed.
   - **Internal names** (variables, functions, files used only in this repo): renamed everywhere they are used.
   - **Leave alone** (language and standard-library names like Python's `CancelledError`, third-party APIs, public library APIs, database columns, config keys, env vars, proper nouns like *Ministry of Defence*, quotes, license text, generated files, `en-GB` locale files): kept, and listed with the reason. <!-- yankeedoodle: ignore -->
4. Uses scripts for the mechanical work (see [Tools](#tools)) and the right model for each judgment call:
   - **Sonnet** leads: it scans, sorts every hit, fixes comments, docs and messages, and checks the result.
   - **Haiku** answers the wording questions Sonnet is unsure about (proper noun? quotation?), in one batch. In long documents, Haiku editors also apply Sonnet's list of fixes (up to three at once, on separate files). Sonnet decides what changes, keeps code blocks out of their hands, and checks every diff afterward.
   - **Opus** gets all the code names in one batch. It decides whether each is safe to rename (public API? looked up by string? a config key users already have?), does the renames or adds deprecated aliases, and runs the tests. If there's nothing to rename, Opus isn't called.

   Use `/yankeedoodle audit --model opus` (or `haiku`) to change the lead model.
5. Reruns the scan and the tests, and leaves the changes **uncommitted** so you can review the diff.

### Tools

The audit agents use three scripts. You can run them yourself too; they only need Python 3.

<!-- yankeedoodle: off -->
| Script | What it does |
|---|---|
| `scan.py` | Finds British spellings, including inside `camelCase`, `snake_case` and `SCREAMING_CASE` names. Every hit has an id and a **kind**: `prose`, `comment`, `docstring`, `string`, `code`, `md-code` (code in docs), `data` (JSON/YAML/TOML), `markup`. |
| `apply.py` | Applies chosen hits from `scan.py --json`. Pick hits by id or kind. By default it only changes prose, comments and docstrings, never names. It checks each word is still where the scan found it, and keeps line endings. |
| `refs.py` | Is a name safe to rename? Lists every use and flags risks: exported, part of a published package, in a manifest or entry point, built at runtime (`f"serialise_{kind}"`), used as a string or data key, mentioned in the docs. Then it gives a verdict: `INTERNAL`, `REVIEW`, `EXTERNAL` or `NOT FOUND`. |

```bash
S=skills/yankeedoodle
python3 $S/scan.py path/to/repo --summary                # counts by kind, word and file
python3 $S/scan.py path/to/repo                          # every hit: #id file:line:col [kind]
python3 $S/scan.py path/to/repo --json > /tmp/hits.json
python3 $S/apply.py /tmp/hits.json --skip 4,9 --dry-run  # fix text in docs/comments, show the diff
python3 $S/refs.py path/to/repo initialiseColour colour_scheme   # safe to rename?
```
<!-- yankeedoodle: on -->

It exits with code 1 when it finds anything, so it also works as a CI check. Words inside URLs and email addresses are ignored. To keep something British on purpose:

- add `yankeedoodle: ignore` in a comment on that line,
- list paths or globs in a `.yankeedoodleignore` file at the repo root (one per line, `#` for comments), or
- pass `--exclude GLOB`.

To skip a whole block, such as a before-and-after example, put `yankeedoodle: off` before it and `yankeedoodle: on` after (in Markdown, as HTML comments: `<!-- yankeedoodle: off -->`).

Other flags: `--identifiers-only` (only hits inside names like `initialiseColour`), and several paths at once. <!-- yankeedoodle: ignore -->

## Example

<!-- yankeedoodle: off -->
```diff
-# Initialise the colour map and analyse behaviour
-def initialiseColourMap(favourite_colours):
+# Initialize the color map and analyze behavior
+def initializeColorMap(favorite_colors):
```
<!-- yankeedoodle: on -->

## Requirements

Python 3 for the scanner. The audit uses Claude Code's subagents. The always-on note needs `sh` and `awk`; Claude Code on Windows provides them through Git Bash.

## Development

```bash
git clone https://github.com/deseret-engineer/Yankeedoodle && cd Yankeedoodle
claude plugin marketplace add "$PWD"            # install from your checkout;
claude plugin install yankeedoodle@yankeedoodle # edits apply on the next session
python3 -m unittest discover tests              # scanner tests
claude plugin validate .
```

## License

MIT
