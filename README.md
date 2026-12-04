# Yankee Doodle

A Claude Code plugin that makes Claude write **American English** instead of British: *color* not *colour*, *organize* not *organise*, *the team is* not *the team are*. It also comes with an **audit** that sends an agent through a codebase to convert British spellings to American ones without breaking anything.

## Install

In Claude Code:

```
/plugin marketplace add deseret-engineer/yankeedoodle
/plugin install yankeedoodle@yankeedoodle
```

Or from a terminal:

```bash
claude plugin marketplace add deseret-engineer/yankeedoodle
claude plugin install yankeedoodle@yankeedoodle
```

## Use

| Command | What it does |
|---|---|
| `/yankeedoodle` | Loads the American English rules for the rest of the session. Claude also loads them on its own when it writes docs, comments, UI text, commit messages or names. |
| `/yankeedoodle audit [path]` | Sends a subagent to convert the codebase at `path` (default: the current directory) to American English, then reports back. |

If another skill or command is also named `yankeedoodle`, use the full name: `/yankeedoodle:yankeedoodle`.

### What the audit does

1. Runs the project's tests once to record a baseline.
2. Scans for British spellings, including inside `camelCase`, `snake_case` and `SCREAMING_CASE` names.
3. Sorts every hit into one of three groups:
   - **Text** (comments, docs, messages, UI copy): fixed.
   - **Internal names** (variables, functions, files used only in this repo): renamed everywhere they are used.
   - **Leave alone** (third-party APIs, public library APIs, database columns, config keys, env vars, proper nouns like *Ministry of Defence*, quotes, license text, generated files, `en-GB` locale files): kept, and listed with the reason.
4. Reruns the scan and the tests, and leaves the changes **uncommitted** so you can review the diff.

You can also run the scanner on its own:

```bash
python3 skills/yankeedoodle/scan.py path/to/repo --summary   # counts by word and by file
python3 skills/yankeedoodle/scan.py path/to/repo             # every hit with context
python3 skills/yankeedoodle/scan.py path/to/repo --json
```

It exits with code 1 when it finds anything, so it also works as a CI check.

## Example

```diff
-# Initialise the colour map and analyse behaviour
-def initialiseColourMap(favourite_colours):
+# Initialize the color map and analyze behavior
+def initializeColorMap(favorite_colors):
```

## Requirements

Python 3 for the scanner. The audit uses Claude Code's subagents.

## License

MIT
