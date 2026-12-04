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
| `/yankeedoodle audit [path]` | Sends a subagent to convert the codebase at `path` (default: the current directory) to American English, then reports back. |

If another skill or command is also named `yankeedoodle`, use the full name: `/yankeedoodle:yankeedoodle`.

When Claude edits existing code, it writes its own new text in American English. It doesn't rewrite British spellings on lines it wasn't changing, and it calls existing functions by their real names, so diffs stay clean. Converting what's already there is the audit's job.

To turn off the always-on note, set `YANKEEDOODLE_REMINDER=off` in your environment (or in `env` in Claude Code's `settings.json`). `/yankeedoodle` still works.

### What the audit does

1. Runs the project's tests once to record a baseline.
2. Scans for British spellings, including inside `camelCase`, `snake_case` and `SCREAMING_CASE` names.
3. Sorts every hit into one of three groups:
   - **Text** (comments, docs, messages, UI copy): fixed.
   - **Internal names** (variables, functions, files used only in this repo): renamed everywhere they are used.
   - **Leave alone** (language and standard-library names like Python's `CancelledError`, third-party APIs, public library APIs, database columns, config keys, env vars, proper nouns like *Ministry of Defence*, quotes, license text, generated files, `en-GB` locale files): kept, and listed with the reason. <!-- yankeedoodle: ignore -->
4. Batches the cases it's unsure about and asks cheap, read-only helper agents for a second opinion: **Haiku** for wording calls (proper noun? quotation?) and **Sonnet** for code calls (public API? used outside the repo?). Their answers are advice. When they're unsure or disagree, the spelling stays as it is and goes on the list for you to decide.
5. Reruns the scan and the tests, and leaves the changes **uncommitted** so you can review the diff.

You can also run the scanner on its own:

```bash
python3 skills/yankeedoodle/scan.py path/to/repo --summary   # counts by word and by file
python3 skills/yankeedoodle/scan.py path/to/repo             # every hit with context
python3 skills/yankeedoodle/scan.py path/to/repo --json
```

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
