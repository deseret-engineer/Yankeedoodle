---
name: yankeedoodle
description: Write in American English, not British. Use whenever writing or editing prose, docs, READMEs, code comments, docstrings, UI strings, error messages, commit messages, or identifiers, so spelling (color, organize, analyze, center, defense, traveled, gray) and grammar/usage follow US conventions. Run "/yankeedoodle audit [path]" to send a subagent through a codebase converting British spellings to American.
argument-hint: "[audit [path] [--model sonnet|opus|haiku]]"
---

# Yankee Doodle: American English

Arguments given: `$ARGUMENTS`

- **If the arguments start with `audit`**, go to [Audit mode](#audit-mode).
- **If there are other arguments** (a file, a folder, some pasted text), treat them as a request to convert that to American English using the rules below. For a single file or text, do it yourself. For a whole folder, use audit mode on it.
- **If there are no arguments** (or this skill loaded on its own), follow the writing rules below for everything you write in this session.

## Writing rules

Write every piece of text you produce in American English: chat replies, docs, comments, docstrings, log and error messages, UI copy, commit messages, PR descriptions, and names you invent for variables, functions, files, and flags.

When you edit an existing file, write your new text in American English, but don't rewrite British spellings on lines you weren't otherwise changing. That makes noisy diffs and can break names other code depends on. Converting a whole codebase is what audit mode is for. Do follow the file's existing names when you call or extend them. If the codebase defines `initialiseColour()`, call it by that name; don't invent `initializeColor()`.

### Spelling

| British | American | Examples |
|---|---|---|
| -our | -or | color, behavior, favorite, honor, labor, neighbor, flavor, humor, rumor, harbor, endeavor, odor, vapor |
| -ise / -isation | -ize / -ization | organize, realize, recognize, initialize, serialize, normalize, optimize, customize, prioritize, authorization, summarize, visualize, synchronize, categorize, utilize, apologize |
| -yse | -yze | analyze, paralyze, catalyze (the noun *analysis* is unchanged) |
| -re | -er | center, theater, meter, liter, fiber, caliber, somber, specter, luster, kilometer |
| -ence | -ense | defense, offense, pretense, license (noun *and* verb) |
| -ogue | -og | catalog, analog (keep *dialogue* in prose; *dialog* for UI boxes) |
| doubled L | single L | traveled, canceled, labeled, modeled, leveled, signaled, fueled, marshaled, equaled, counselor, counseling, marvelous, jewelry, woolen |
| single L | doubled L | enroll, enrollment, fulfill, fulfillment, installment, skillful, willful, instill, distill, enthrall |
| ae / oe | e | pediatric, anemia, anesthesia, hemoglobin, leukemia, diarrhea, edema, encyclopedia, esophagus, estrogen, fetus, maneuver, cesium, eon, paleontology (*aesthetic* and *archaeology* are both fine as is) |
| -ement | -ment | judgment, judgmental, acknowledgment |
| misc. | | gray, program, tire, check (bank), aluminum, plow, mold, smolder, skeptic, curb, draft, story (floor), pajamas, cozy, mustache, aging, artifact, sulfur, sulfate, specialty, math, airplane, practice (verb too), oriented, focused, benefited, percent |

Note the exceptions American English keeps: *advertise, advise, compromise, exercise, expertise, franchise, improvise, promise, revise, supervise, surprise, televise* stay with -ise. *Canceled* is single L, but *cancellation* is double; *controlled*, *compelled* and *propelled* keep both L's (the stress falls on the last syllable). *Queueing* and *queuing* are both fine in American English.

### Grammar and usage

- **Collective nouns are singular.** "The team *is* shipping," "Apple *has* announced," "the government *says*." (Not "the team are.")
- **Past participle of *get*** is *gotten* where it means obtained or became ("it has gotten slower").
- **Past tense**: *learned, spelled, dreamed, burned, leaped, spoiled, smelled*, not *learnt, spelt, dreamt, burnt*.
- ***While* / *among*** instead of *whilst* / *amongst*. ***Toward***, *forward*, *afterward* without the -s.
- **Prepositions**: *on the weekend* (not *at the weekend*), *different from* or *different than* (not *different to*), *Monday through Friday* (not *Monday to Friday*), *on a team* (not *in a team*), *fill out a form*, *in the hospital*, *protest the decision* (not *protest against*), *write to someone* or *write someone*.
- **Punctuation**: put periods and commas *inside* closing quotation marks ("like this," she said). Use double quotes first, single quotes for quotes within quotes. Use the serial (Oxford) comma. Write *Mr.*, *Dr.*, *Mrs.* with a period.
- **Dates and numbers**: month-first (December 3, 2026; 12/03/2026), ISO 8601 (2026-12-03) is fine in technical contexts. *Percent* is one word. Prefer *one hundred twenty*, not *one hundred and twenty*.
- **Vocabulary** (American first, British in parentheses): apartment (flat), elevator (lift), truck (lorry), gas (petrol), cell phone (mobile), line (queue, in prose; *queue* is fine for the data structure), vacation (holiday), trash or garbage (rubbish), sidewalk (pavement), zip code (postcode), parking lot (car park), period (full stop), parentheses (brackets; *brackets* means `[ ]`), check (the bill, at a restaurant), résumé (CV, except in academia), schedule (timetable), soccer (football, when it means association football), math (maths), cookie (biscuit), fall or autumn (autumn).
- **Shall** sounds British or legal in everyday text; use *will* or *should*.
- **Times**: *2:30 p.m.* or *2:30 PM* in prose (not *14.30* or *half two*); 24-hour times are fine in logs and technical output.

### Leave alone

Do not "Americanize" things that must stay as they are:

- Proper nouns and titles: *Ministry of Defence*, *Royal Opera House*, *Centre Pompidou*, *Labour Party*, *Harbour Bridge*, book and paper titles.
- Direct quotations, legal text, and license texts (LICENSE, NOTICE, copyright headers).
- Names fixed by someone else: the language and its standard library (Python's `asyncio.CancelledError`, Elixir's `@behaviour`), third-party APIs and their arguments, library and package names (the Python `colour` package stays `colour`), config keys a tool reads, database columns, wire formats, URLs, environment variables other programs set, CLI flags users already rely on.
- Existing British spellings in code you're only passing through (see above): leave them unless you're asked to convert, or you're running an audit.
- Content that is deliberately British: `en-GB` locale or translation files, a British author's own voice when the user asks for it.
- If the user explicitly asks for British English, the user wins.

## Audit mode

`/yankeedoodle audit [path]` converts a codebase to American English. **Delegate it**: launch one subagent with the Agent tool (`subagent_type: "general-purpose"`, `model: "sonnet"`, `description: "Americanize codebase spelling"`) and do not edit files yourself while it runs. Sonnet leads the audit and fixes the text. It hands any code renames to an Opus agent, and unsure wording questions to Haiku. If the user names a different model for the lead (for example `audit --model opus`), use that instead; leave the flag out of the target path. If you have no way to launch a subagent, do the audit yourself by following `audit.md` directly.

Target directory: the path after `audit` in the arguments if one was given, otherwise the current working directory. Resolve it to an absolute path before writing the brief.

Brief the subagent with this prompt, filling in the two paths:

> Convert the codebase at `<TARGET>` from British to American English. Your full instructions are in `<SKILL_DIR>/audit.md`; read that file first and follow it exactly. The scanner is `<SKILL_DIR>/scan.py`. When done, reply with the report format that file describes.

`<SKILL_DIR>` is the directory this SKILL.md lives in: `${CLAUDE_SKILL_DIR}`. If that still reads literally as a variable, use the "Base directory for this skill" path shown when the skill loaded. It must be an absolute path, since the subagent can't see this skill.

Before launching: if the target is a git repository with uncommitted changes, tell the user, since the audit's edits will mix with theirs; continue unless they object. If the target is not under version control, warn that changes won't be easy to revert and ask before proceeding.

While it works, the subagent may launch an Opus agent for code renames, and Haiku agents for unsure wording and bulk edits in long documents; that's expected.

When the subagent finishes, relay its report to the user: what was changed, the identifier renames, anything skipped and why, what the second opinions settled, what needs the user's decision, and the test result.
