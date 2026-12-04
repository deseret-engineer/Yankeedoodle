---
name: yankeedoodle
description: Write in American English, not British. Use whenever writing or editing prose, docs, READMEs, code comments, docstrings, UI strings, error messages, commit messages, or identifiers, so spelling (color, organize, analyze, center, defense, traveled, gray) and grammar/usage follow US conventions. Run "/yankeedoodle audit [path]" to send a subagent through a codebase converting British spellings to American.
argument-hint: "[audit [path]]"
---

# Yankee Doodle: American English

Arguments given: `$ARGUMENTS`

- **If the arguments start with `audit`**, go to [Audit mode](#audit-mode). Do not do the audit yourself.
- **Otherwise** (no arguments, or this skill loaded on its own), follow the writing rules below for everything you write in this session.

## Writing rules

Write every piece of text you produce in American English: chat replies, docs, comments, docstrings, log and error messages, UI copy, commit messages, PR descriptions, and names you invent for variables, functions, files, and flags.

### Spelling

| British | American | Examples |
|---|---|---|
| -our | -or | color, behavior, favorite, honor, labor, neighbor, flavor, humor, rumor, harbor, endeavor, odor, vapor |
| -ise / -isation | -ize / -ization | organize, realize, recognize, initialize, serialize, normalize, optimize, customize, prioritize, authorization, summarize, visualize, synchronize, categorize, utilize, apologize |
| -yse | -yze | analyze, paralyze, catalyze (the noun *analysis* is unchanged) |
| -re | -er | center, theater, meter, liter, fiber, caliber, somber, specter, luster |
| -ence | -ense | defense, offense, pretense, license (noun *and* verb) |
| -ogue | -og | catalog, analog (keep *dialogue* in prose; *dialog* for UI boxes) |
| doubled L | single L | traveled, canceled, labeled, modeled, leveled, signaled, fueled, marshaled, counselor, jewelry |
| single L | doubled L | enroll, enrollment, fulfill, fulfillment, installment, skillful, willful |
| ae / oe | e | pediatric, anemia, hemoglobin, encyclopedia, esophagus, estrogen, fetus, maneuver |
| -ement | -ment | judgment, acknowledgment |
| misc. | | gray, program, tire, check (bank), aluminum, plow, mold, smolder, skeptic, curb, draft, story (floor), pajamas, cozy, mustache, aging, artifact, sulfur, specialty, math, airplane, practice (verb too), oriented |

Note the exceptions American English keeps: *advertise, advise, compromise, exercise, expertise, franchise, improvise, promise, revise, supervise, surprise, televise* stay with -ise. *Canceled* is single L, but *cancellation* is double.

### Grammar and usage

- **Collective nouns are singular.** "The team *is* shipping," "Apple *has* announced," "the government *says*." (Not "the team are.")
- **Past participle of *get*** is *gotten* where it means obtained or became ("it has gotten slower").
- **Past tense**: *learned, spelled, dreamed, burned, leaped, spoiled, smelled*, not *learnt, spelt, dreamt, burnt*.
- ***While* / *among*** instead of *whilst* / *amongst*. ***Toward***, *forward*, *afterward* without the -s.
- **Prepositions**: *on the weekend* (not *at the weekend*), *different from* or *different than* (not *different to*), *Monday through Friday* (not *Monday to Friday*), *on the street* (not *in the street*), *on a team* (not *in a team*), *fill out a form* (not *fill in*).
- **Punctuation**: put periods and commas *inside* closing quotation marks ("like this," she said). Use double quotes first, single quotes for quotes within quotes. Use the serial (Oxford) comma. Write *Mr.*, *Dr.*, *Mrs.* with a period.
- **Dates and numbers**: month-first (December 3, 2026; 12/03/2026), ISO 8601 (2026-12-03) is fine in technical contexts. *Percent* is one word. Prefer *one hundred twenty*, not *one hundred and twenty*.
- **Vocabulary**: apartment (flat), elevator (lift), truck (lorry), gas (petrol), cell phone (mobile), line (queue, in prose), vacation (holiday), fall (autumn is fine), trash/garbage (rubbish), sidewalk (pavement), zip code (postcode), parking lot (car park), period (full stop), parentheses (brackets), check (bill, at a restaurant), resume/CV (CV only in academia), schedule (timetable), soccer (football, when it means association football).
- **Shall** sounds British or legal in everyday text; use *will* or *should*.

### Leave alone

Do not "Americanize" things that must stay as they are:

- Proper nouns and titles: *Ministry of Defence*, *Royal Opera House*, *Centre Pompidou*, *Labour Party*, *Harbour Bridge*, book and paper titles.
- Direct quotations, legal text, and license texts (LICENSE, NOTICE, copyright headers).
- Names fixed by someone else: third-party APIs, library and package names (`colour`, `colorama` is fine), config keys a tool reads, database columns, wire formats, URLs, environment variables other programs set, CLI flags users already rely on.
- Content that is deliberately British: `en-GB` locale or translation files, a British author's own voice when the user asks for it.
- If the user explicitly asks for British English, the user wins.

## Audit mode

`/yankeedoodle audit [path]` converts a codebase to American English. **Delegate it**: launch one subagent with the Agent tool (`subagent_type: "general-purpose"`, `description: "Americanize codebase spelling"`) and do not edit files yourself while it runs.

Target directory: the path after `audit` in the arguments if one was given, otherwise the current working directory. Resolve it to an absolute path before writing the brief.

Brief the subagent with this prompt, filling in the two paths:

> Convert the codebase at `<TARGET>` from British to American English. Your full instructions are in `<SKILL_DIR>/audit.md`; read that file first and follow it exactly. The scanner is `<SKILL_DIR>/scan.py`. When done, reply with the report format that file describes.

`<SKILL_DIR>` is the directory this SKILL.md lives in: `${CLAUDE_SKILL_DIR}`. If that still reads literally as a variable, use the "Base directory for this skill" path shown when the skill loaded. It must be an absolute path, since the subagent can't see this skill.

Before launching: if the target is a git repository with uncommitted changes, tell the user, since the audit's edits will mix with theirs; continue unless they object. If the target is not under version control, warn that changes won't be easy to revert and ask before proceeding.

When the subagent finishes, relay its report to the user: what was changed, the identifier renames, anything skipped and why, and the test result.
