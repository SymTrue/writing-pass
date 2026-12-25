# writing-pass

A clean scanner result does not mean a draft was rewritten. writing-pass is a Claude Code skill that makes the rewrite checkable: a script hands out a receipt for a text only after the stages were written down and the result passed.

The check refuses a skipped stage, an outline that did not change, a number or name your facts do not contain, a dash, a hidden character, a scanner hit, a missing audit, more than two interventions, and a batch where two pieces open the same way.

## Install

You need Python 3 and Git. The scripts use the standard library only. Tested on Windows with Python 3.14.

```
git clone https://github.com/SymTrue/writing-pass
git clone https://github.com/markpyvo/un-slop writing-pass/skills/un-slop
git -C writing-pass/skills/un-slop checkout 38171b1
```

Then copy the folders inside `writing-pass/skills/` into `~/.claude/skills/`. If you already have a skill called `humanizer` or `structural-humanizer`, back it up first, because the copy would replace it.

`un-slop` is a separate download from its author, markpyvo. That repository has no licence file, so its text is not included here.

Last, open `voice-guide/SKILL.md` and fill in the section about your own voice. Left blank, the pass can only enforce the general rules. If you already keep your own style skill at `human-writing/SKILL.md`, the pass reads that in place of `voice-guide`.

## Use

Ask Claude Code for the writing pass on your text. It reads every skill file, writes each stage into `piece.json` and runs the check. The stages run in this order: facts, voice guide, `un-slop`, `humanizer`, `structural-humanizer`, two scanners, hidden character cleaner, fact check.

The same steps by hand:

```
python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py read 1
python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py read 2
python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py read 3
python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py check piece.json --words <12 words>
python -X utf8 ~/.claude/skills/writing-pass/scripts/full_pass.py verify file.txt
```

`read` prints the skill files with 12 check words hidden in them, and `check` wants those words in order. A reading expires after 6 hours. The fields of `piece.json` are listed at the top of `full_pass.py`. `verify` exits 0 if that exact text has a receipt.

Receipts go to `~/.claude/state/writing_pass`. Set `WRITING_PASS_HOME` to use another folder.

### Optional hook

The script can stop Claude Code from writing a caption file that has no receipt. Add this to your `settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit|MultiEdit",
        "hooks": [{ "type": "command", "command": "python -X utf8 \"$HOME/.claude/skills/writing-pass/scripts/full_pass.py\" hook" }]
      }
    ]
  }
}
```

By default it guards any `.txt` file under a `captions` folder. To guard other paths, set `WRITING_PASS_GUARD` to a regular expression.

## Tests

From the clone, with `un-slop` in place:

```
python -X utf8 -m unittest discover -s skills/writing-pass/scripts
```

## Limits

The scanners catch mechanical tells and nothing deeper. The name check misses a name that opens a sentence, so read for those yourself. Nothing here promises a result from any AI detector.

## Credits and licence

`humanizer` is by blader (Siqi Chen), MIT, with a pattern catalogue drawn from Wikipedia under CC BY-SA 4.0. `structural-humanizer` is from humanizer-stack by Jens Heitmann, MIT, and rests on the StoryScope study (arXiv 2604.03136). The copy scanner and copy tells come from vibecoded-design-tells by Carter Johnson, MIT. The full notices are in `ATTRIBUTION.md`.

Everything written for this repository is MIT. See `LICENSE`.
