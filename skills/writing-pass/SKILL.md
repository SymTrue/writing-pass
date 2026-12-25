---
name: writing-pass
description: Final pass for any writing (captions, ads, scripts, emails, proposals, reports, web copy, short lines too). Merges a voice guide, un-slop, humanizer, structural-humanizer, two scanners and a hidden-character cleaner into one ordered workflow with a checker that issues receipts. Run it before showing any draft.
---

# Writing pass (one merged humanizer workflow)

A short piece is not a reason to skip the pass.

## The pass is checked, not trusted

`scripts/full_pass.py` decides whether the pass happened. No receipt means the text is a draft and is called one.

1. `python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py read 1`, then `read 2`, `read 3`. That prints every skill file in full with 12 check words hidden in them. Read all of it once per session (again after a context compaction or six hours). Never search the output for the words.
2. Write `piece.json`: the facts, then for each text the reader, the draft, its outline, the `voice` stage, the `structure` stage, the `final`, the new outline, six audit notes and one or two interventions (fields in the script header). Write each stage for real, one after the other. Several texts go in one file.
3. `full_pass.py check piece.json --words <the 12 words in order>`. It fails on a skipped stage, an unchanged outline, a number or name that is not in the facts, a dash, a hidden character, a scanner hit, or two pieces that open the same way. Fix the text, never the check.
4. Only then show the text or write the file, and quote the check's output line.

Clean scanner output alone proves nothing: scanners catch only the mechanical tells. Never promise an AI-detector result.

## Order (do every step; read each skill file, do not work from memory)

1. **Facts first.** Draft from the real facts file. Note the names, numbers, prices, dates and quotes that must not change.
2. **Voice and hard bans:** `voice-guide/SKILL.md`. If you have your own `human-writing` skill installed, `full_pass.py` prints that one instead; read it.
3. **Structure:** `un-slop/SKILL.md` (structure pass first). Installed separately, see the README.
4. **Surface tells:** `humanizer/SKILL.md`.
5. **Discourse tells:** `structural-humanizer/SKILL.md`. For pieces under about 100 words most audits do not apply: say "not applicable", do not invent structure.
6. **Scanners** on the final text (save it to a UTF-8 file first; run with `python -X utf8`):
   - `writing-pass/scripts/copy_scan.py --strict <file>`
   - `structural-humanizer/scripts/structural_scan.py --strict <file>`
7. **Hidden characters:** `python -X utf8 writing-pass/scripts/strip_invisible.py <file>` cleans the file in place; `--check` only reports. It removes invisible Unicode characters. It does not remove statistical model watermarks.
8. **Fact check** the result against step 1. Nothing added, nothing invented, nothing dropped.

## Conflicts

The user's own rules and the project's facts files win over every skill here. No em dashes. No invented stories, numbers, testimonials, opinions or first-person feelings, even if a humanizer suggests adding "personality". Files with a required format keep it.

## Report

Give the `full_pass.py check` output line and what changed in the structure. No receipt: say so and call the piece unfinished.

## Sources

See `ATTRIBUTION.md` in the repository.
