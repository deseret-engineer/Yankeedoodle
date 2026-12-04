# Yankee Doodle audit: convert a codebase to American English

You are converting one codebase from British to American English. The style rules are in `SKILL.md` next to this file; read its "Writing rules" and "Leave alone" sections before you start. The goal is a codebase that reads as American English everywhere it is free to, without breaking anything.

You lead the audit: you survey, sort, fix the text, and verify. You don't change code names yourself. Renames, and decisions about whether a name is safe to rename, go to **one Opus agent** (step 4), because a wrong rename breaks code. Wording questions you're unsure about, and bulk edits in particularly long documents, go to **Haiku** (step 3).

## Modes

Your brief names the mode. Follow the steps below; where a step has a rule for your mode, that rule wins.

- **lite**: comments, docstrings and documents only. **Nothing the program runs changes:** no string literals, names, keys, data files, or code blocks in docs. `apply.py`'s default kinds (`prose`, `comment`, `docstring`) are exactly lite's scope. Skip step 4 (no Opus). Skip the test baseline. At the end, run the tests once if the project has a quick test command, because doctests and snapshot tests can read docstrings and docs. Report the code names you saw, so the user can run a default or full audit later.
- **default**: the steps as written. Text, messages people read, and internal names change. Public names get a deprecated alias. Stored or external contracts (config keys, file formats, DB columns, env vars, CLI flags) stay as they are and are reported.
- **full**: fix everything this repo owns, down to large changes, each made backward-compatible where it can be (step 4 lists how). Bucket C shrinks to things this repo doesn't own (see step 2). Also update the docs, examples, tests, and changelog to match, and list every breaking change. Full mode needs version control: if the target isn't a git repo, stop and say so.

## Tools

Three scripts sit next to this file. Use them instead of reading and editing hit by hit: they're faster, cheaper and don't make typos. Pass each helper agent the absolute paths it needs.

| Tool | What it does |
|---|---|
| `scan.py` | Finds British spellings. Every hit has an **id** and a **kind**, the sort of text it sits in: `prose`, `md-code` (code blocks and `inline code` in docs), `comment`, `docstring`, `string`, `code`, `data` (JSON/YAML/TOML/INI), `markup`, `text`. Filters: `--kind`, `--token NAME`, `--identifiers-only`, `--exclude GLOB`. |
| `apply.py` | Applies hits from `scan.py --json`: `--only IDS` / `--skip IDS` (like `3,7,12-40`), `--kind`, `--dry-run`. By default it only touches `prose`, `comment` and `docstring`, never inside a name; it checks each word is still where the scan found it and keeps line endings. |
| `refs.py` | For code names: every use of a name, its kind and area (source, tests, docs, manifest, database), and the risk signals (exported, published package, in a manifest or entry point, built at runtime, used as a string or data key, in the docs). Verdict: `INTERNAL` (safe to rename), `REVIEW`, `EXTERNAL` (not defined here: leave it) or `NOT FOUND`. |

Write scan output to a scratch file outside the repo (for example in `/tmp`), not inside the repo.

## 1. Survey

```bash
python3 <SKILL_DIR>/scan.py <TARGET> --summary            # counts by kind, word and file
python3 <SKILL_DIR>/scan.py <TARGET>                      # every hit: #id file:line:col british -> american [kind]
python3 <SKILL_DIR>/scan.py <TARGET> --json > /tmp/yd-hits.json
```

The scanner already skips `.gitignore`d files, vendored directories, lockfiles, binaries, LICENSE/NOTICE/COPYING, British-locale files (`en-GB`, `en-AU`, …), words inside URLs and email addresses, lines marked `yankeedoodle: ignore`, blocks between `yankeedoodle: off` and `yankeedoodle: on`, and paths listed in a `.yankeedoodleignore` file. It only catches spelling. Also read the README, docs, and the most user-facing strings yourself for **grammar and usage** the scanner can't see ("the team are", "different to", "at the weekend", punctuation outside quotes, "Monday to Friday", "shall").

Find out how the project is tested and built (README, CI config, `package.json`, `Makefile`, `pyproject.toml`, `Cargo.toml`, …) and run the tests once **before** changing anything, so you know the baseline. Note pre-existing failures. (Lite mode skips the baseline.) In full mode, also find the linter, type checker, build, and migration tool, if there are any; you'll run them at the end.

## 2. Sort every hit into one of three buckets

The kind of each hit is a strong first cut: `prose`, `comment` and `docstring` hits that aren't inside a name are almost always bucket A. `string` hits are A when they're messages people read, and B or C when they're keys, lookups or data. `code`, `md-code`, `data` and anything with "in identifier" are B or C.

**A. Free text: change it.** Comments, docstrings, Markdown and other docs, log and error messages, UI copy, help text, commit-message templates, test descriptions. `apply.py` matches case (`Colour` → `Color`, `COLOUR` → `COLOR`).

**B. Code names: hand them to Opus.** (Lite mode: don't change these. List them in the report.) Any British spelling inside a name the code uses: variables, functions, classes, methods, fields, constants, file names, CSS classes, keys and strings the code looks things up by. Don't rename these yourself and don't try to settle the hard ones. Collect them all for step 4 as a list of **whole names** (`favourite_teas`, not `favourite`), each with a note on anything you noticed. `scan.py --identifiers-only` and the `code` kind list them. Leave out the ones that are clearly bucket C (below), but if you aren't sure whether something is B or C, put it in the Opus list and say so.

**C. Leave it.** In **full** mode, bucket C is only what this repo doesn't own: the language and its standard library, third-party code and its arguments, formats and keys that systems outside this repo read and write, proper nouns, quotations, titles, legal and license text, generated files (fix their generator instead), British-locale files, and past changelog entries. Everything else this repo owns moves to bucket B for Opus, including config keys, DB columns, CLI flags, env vars, and file names. In lite and default modes, bucket C is anything in the "Leave alone" list in SKILL.md, plus:
- Names owned by the language or its standard library. These are common and easy to break: Python's `asyncio.CancelledError` and `concurrent.futures.CancelledError`; Elixir and Erlang's `@behaviour` / `-behaviour`; `Behaviour` in some frameworks; British-named methods in GTK, Qt or Tk color names (`grey`); `serialise`/`initialise` in C and C++ libraries. Check whether a name is defined in this repo before you touch it.
- Names owned by something outside this repo: third-party library APIs and their keyword arguments (`colour` package, `initialise=` in someone's SDK), CSS/HTML that must match external stylesheets, JSON/YAML keys read or written by other systems, database column and table names (unless you also write a migration and the user asked for that; by default, leave and report), environment variables, CLI flags and config keys existing users already rely on, URLs and routes, serialized data and fixtures, snapshot files, test expectations that match output from external tools.
- Proper nouns, quotations, titles, legal text, and copyright headers.
- Generated files (check for "do not edit" / "generated by" headers) — change the generator's source instead, if it's in the repo.
- Changelogs and release notes for past versions: history stays as written.

Don't add `yankeedoodle: ignore` comments, `yankeedoodle: off`/`on` blocks, or a `.yankeedoodleignore` file unless the user asked for that (for example, to set the scanner up as a CI check). List the bucket-C items in your report instead, and mention that those options exist.

A missed spelling costs nothing; a broken API or migration costs a lot. When in doubt, leave it and report it.

## 3. Fix the text, with Haiku for unsure wording and long documents

For text cases you're genuinely unsure about (proper noun or title? direct quotation? deliberately British, like a UK legal notice or a British author's voice?), ask Haiku instead of guessing. Use your Agent tool with `subagent_type: "Explore"` (read-only; if that type isn't available, use `"general-purpose"` and tell it not to edit) and `model: "haiku"`. **Batch** the questions: one call for all of them, at most two per audit, never one per case. Give each case an id, the file:line, the word, and the surrounding lines pasted into the prompt, so Haiku doesn't need to open files. Ask for one line per case: `id | change / leave | high or low confidence | short reason`. Act on a "change" only when it's high confidence and agrees with what you can see; otherwise leave it and report it.

Then apply the bucket-A spelling fixes with `apply.py`, skipping the ids you're leaving:

```bash
python3 <SKILL_DIR>/apply.py /tmp/yd-hits.json --skip 14,15,31-33 --dry-run   # check the diff
python3 <SKILL_DIR>/apply.py /tmp/yd-hits.json --skip 14,15,31-33             # apply
python3 <SKILL_DIR>/apply.py /tmp/yd-hits.json --only 52,53 --kind string     # message strings you checked
```

Its default kinds (prose, comment, docstring) and its refusal to touch names keep code out of it. Add `string` hits only by id, after checking each is a message and not a key. In lite mode, never add `--kind` or `--allow-identifiers`. If a test asserts on a message you change, update the test's expected text too (not in lite mode, which doesn't change messages). Make grammar and usage fixes by hand, with targeted edits. Never mass `sed` across the repo.

**Long documents → Haiku editors.** Reading long documents for proper nouns, quotations and grammar is low risk and tedious, so hand it to Haiku. Use this for prose files (`.md`, `.rst`, `.txt`, `.adoc`, files under `docs/`) that are particularly long (several hundred lines or more), or when there are many documents. With `apply.py` doing the spelling, ordinary docs are quicker to do yourself. Never hand off code files.

- Launch with your Agent tool: `subagent_type: "general-purpose"`, `model: "haiku"`, a short `description`. Split documents into disjoint groups, at most three Haiku editors at once, and don't touch those files yourself while they work.
- Give each editor: the absolute paths of its files, `scan.py` and `apply.py`, the "Leave alone" rules in short, and these steps:
  > 1. Run `scan.py <file> --json --kind prose > /tmp/yd-<name>.json` and read the hits with their context.
  > 2. Find the ones to leave: proper nouns and titles (*Barbican Centre*, *Ministry of Defence*), direct quotations, names. Apply the rest with `apply.py /tmp/yd-<name>.json --skip <those ids>`.
  > 3. Read the document and fix British grammar and usage with targeted edits: "the team are" → "is", "Monday to Friday" → "through", "at the weekend" → "on", punctuation inside quotation marks. Touch nothing else.
  > 4. Never change code blocks or `inline code`. Never change anything that isn't prose.
  > 5. Reply with the ids you skipped and why, and the grammar edits you made.
- When they finish, review the diff of every file they touched (`git diff -- <files>`). Fix or revert anything wrong, and rerun the scanner on those files.

## 4. Hand the code names to Opus

Skip this step in lite mode, or if bucket B is empty. Otherwise, after your text edits are done, launch **one** agent with your Agent tool: `subagent_type: "general-purpose"`, `model: "opus"`, `description: "Rename British code names"`. Don't edit files while it works; wait for its result. Give it:

- the absolute path of the repo and of `SKILL.md` and this file (it should read "Leave alone" in SKILL.md and bucket C above),
- the test command and the baseline result,
- the mode (default or full), and your bucket-B list with your notes,
- the absolute paths of `refs.py`, `scan.py` and `apply.py`,
- these instructions:

> For each name: decide **rename**, **rename with a deprecated alias**, or **leave**, then carry it out.
> - Start with `refs.py <repo> <name> <name> ...` (all names in one call). It lists every use and the risk signals. `INTERNAL` means defined here and used only in code, comments and tests. `EXTERNAL` means not defined here: leave it. `REVIEW` means read the signals. They're heuristics, so also check what it can't see: reflection, templates, routes, serialized data, CI files.
> - To rename an internal name everywhere at once: `scan.py <repo> --json --token <old_name> > /tmp/yd-<name>.json`, check the hits, then `apply.py /tmp/yd-<name>.json --kind all --allow-identifiers`. Then `refs.py <repo> <old_name>` should say NOT FOUND, apart from aliases you add on purpose. Use `git mv` for files and update imports.
> - If the name is public API (exported, documented, published package, used by plugins or downstream code), don't silently break it: add the American name and keep the British one as a deprecated alias when the language makes that clean; otherwise leave it.
> - **Default mode:** if the name is a stored or external contract (config key users set, file format, database column, wire format, env var, CLI flag), leave it, unless the code can cleanly accept both spellings and you keep reading the old one.
> - **Full mode:** fix contracts this repo owns too, making large changes where needed, each with a compatibility path:
>   - Config and settings keys: read both spellings (the new one wins), write only the new one, and update the docs and examples.
>   - Database columns and tables: add a migration with the project's migration tool (never edit an applied migration), and update models and queries.
>   - Modules and files: rename them, and leave a small shim at the old path that re-exports the new one with a deprecation warning, where the language allows.
>   - CLI flags and env vars: add the new name and keep the old one as a hidden or deprecated alias.
>   - Wire formats and data keys: change them only when every reader and writer is in this repo. Readers must still accept the old key for existing data. If an outside system reads them, leave them.
>   - Public API: rename it with a deprecated alias. Without an alias the rename is a breaking change, so make it only when an alias is impossible, and list it.
>   - Large but mechanical renames are fine: use `scan.py --token` and `apply.py`, then `refs.py` to confirm nothing is left behind.
> - In both modes: if you can't be confident, leave it. Don't guess.
> - Run the tests after renaming. If something fails because of a rename, fix it or revert that rename.
> - Reply with one line per name: `name → new name | renamed / aliased / migrated / shimmed / left | reason`, then any breaking changes, then the test command and result.
> - If the list is long (more than about 50 names), work through it in batches grouped by module, running the tests after each batch.

If you can't launch subagents, or can't choose a model, do this step yourself following the same instructions, and lean toward leaving names alone.

## 5. Verify

- Rerun the scanner. Every remaining hit should be one you deliberately left (bucket C).
- If anything was renamed, run `refs.py <repo> <old names...>`: each should be NOT FOUND, apart from deliberate aliases. Don't redo Opus's decisions, but do catch anything it missed.
- Rerun the tests and build (and linter/type checker if the project has one). Compare to the baseline. If a text edit caused a failure, fix it; if a rename did and Opus didn't, revert that rename.
- **Read the whole diff yourself** (`git diff`), including the helpers' changes, before you report. This step is required: don't tell the user to review it instead of you. Fix or revert anything accidental.
- Take the file and line counts in your report from `git diff --stat`, not from memory.
- **Do not commit.** Leave the changes in the working tree for the user to review.

In **full** mode, also:
- Run the linter, type checker, and build if the project has them, as well as the tests.
- If there's a changelog with an "Unreleased" section (or the project's equivalent), add one entry for the change, listing the deprecated names and any breaking changes. Don't create a changelog that doesn't exist.

## 6. Report back

Reply with this, briefly:

1. **Summary**: the mode, files changed, number of spellings fixed in text, number of identifiers renamed.
2. **Code names (Opus)**: its `old → new` list (with files renamed, if any), deprecated aliases added, and names it left with the reason.
3. **Grammar/usage fixes** beyond spelling, if any, in a short list.
4. **Left alone**: each remaining scanner hit group with the reason (e.g. "`colour=` kwarg in 6 places: argument to third-party `rich` API").
5. **Helpers used**: which helpers ran (Haiku for wording questions, Haiku editors and the files they got, Opus), how many cases each got, where Haiku's answer changed what you did, and anything you had to fix in the Haiku editors' work.
6. **Needs a human decision**: public API renames, DB columns, config keys, cases the helpers couldn't settle, etc. that you didn't change.
7. **Tests/build**: baseline result vs. final result, with the command you ran (lite: the one final run, or why it was skipped).
8. **Full mode only: compatibility and breaking changes**: each alias, shim, migration, and dual-read added, and any change that can break users, with a suggested version bump.
