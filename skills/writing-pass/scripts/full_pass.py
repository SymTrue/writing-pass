"""The full writing pass, checked. A text only counts as passed when this issues a receipt for it.

  read 1|2|3              print the skill files, with check words hidden in them
  check piece.json --words w1 ... w12     run every check, then write a receipt per piece
  verify file.txt         exit 0 if this exact text has a receipt, 1 if not
  hook                    PreToolUse: refuses caption files whose text has no receipt

piece.json: {"facts": "text, or a path to a .txt", "pieces": [{name, reader, draft, draft_outline[], voice,
structure, final, final_outline[], audits{theme, tidiness, emotion, specificity, reader, shape}, interventions[1-2]}]}
"""
import difflib, hashlib, json, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]


def voice_doc(skills):
    """Your own human-writing skill, if you have one, takes the place of the bundled voice guide."""
    return 'human-writing/SKILL.md' if (skills / 'human-writing/SKILL.md').is_file() else 'voice-guide/SKILL.md'


DOCS = [voice_doc(SKILLS), 'un-slop/SKILL.md', 'humanizer/SKILL.md', 'humanizer/references/copy-tells.md',
        'structural-humanizer/SKILL.md', 'structural-humanizer/references/genre-calibration.md']
PARTS = {1: DOCS[:2], 2: DOCS[2:3], 3: DOCS[3:]}
# Receipts live outside any project, so every session and profile sees the same ones.
HOME = Path(os.environ.get('WRITING_PASS_HOME') or Path.home() / '.claude/state/writing_pass')
AUDITS = ('theme', 'tidiness', 'emotion', 'specificity', 'reader', 'shape')
HOURS = 6
SHORT = 40  # words; a piece this short has no outline to rework
# Which files the hook guards: a regular expression on the path, with forward slashes.
CAPTION = re.compile(os.environ.get('WRITING_PASS_GUARD') or r'/captions/.*\.txt$', re.I)
INSTALL = 'git clone https://github.com/markpyvo/un-slop, then check out 38171b1 (see README)'


def marked(folder):
    """Copies the skill files into folder with two check words in each. Returns the words in reading order."""
    words = []
    for n, doc in enumerate(DOCS):
        lines = (SKILLS / doc).read_text('utf8').splitlines()
        spots = [random.randint(len(lines) // 4, len(lines) // 2), random.randint(len(lines) * 3 // 4, len(lines))]
        for add, spot in enumerate(spots):
            words.append(''.join(random.choice('bcdfghjkmnpqrstvwxz') for _ in range(7)))
            lines.insert(spot + add, f'[check word: {words[-1]}]')
        (Path(folder) / f'{n + 1}_{doc.split("/")[0]}_{Path(doc).stem}.md').write_text('\n'.join(lines), 'utf8')
    return words


def words_ok(want, got):
    return bool(want) and list(want) == [str(w).strip().lower() for w in got]


def norm(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').strip().split('\n'))


def key(text):
    return hashlib.sha256(norm(text).encode('utf8')).hexdigest()


def scan(text):
    """Both scanners in strict mode, plus the hidden-character check."""
    out = []
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'final.txt'
        f.write_text(text, 'utf8')
        for tool in (HERE / 'copy_scan.py', SKILLS / 'structural-humanizer/scripts/structural_scan.py'):
            p = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(tool), '--strict', str(f)],
                               capture_output=True, text=True, encoding='utf8', errors='replace', timeout=30)
            if p.returncode:
                out.append(f'{tool.stem}: {" ".join((p.stdout + p.stderr).split())[:300]}')
    hidden = re.findall('[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]', text)
    if hidden:
        out.append(f'{len(hidden)} hidden characters')
    return out


def unknown(text, facts, titles=()):
    """Numbers and mid-sentence names that the facts do not contain. A name that opens a sentence is not caught: read for those."""
    low = facts.lower()
    for t in titles:  # a card that points at another card's title is not naming a person
        text = text.replace(' ' + t, ' ' + t[:1].lower() + t[1:])
    have = set(re.findall(r'\d+', facts))
    text = re.sub(r'#\w+', '', text)
    bad = [n for n in re.findall(r'\d+', text) if n not in have]
    for m in re.finditer(r"(?<=[a-z0-9,] )([A-Z][A-Za-z]+)", text):
        word = m.group(1)
        if word != 'DM' and not re.search(r'\b' + re.escape(word.lower()) + r'\b', low):
            bad.append(word)
    return sorted(set(bad))


def problems(p, facts):
    out = []
    for k in ('reader', 'draft', 'voice', 'structure', 'final'):
        if not str(p.get(k, '')).strip():
            out.append(f'missing stage: {k}')
    if out:
        return out
    final, draft = p['final'], p['draft']
    if len(draft.split()) >= SHORT:
        a, b = p.get('draft_outline') or [], p.get('final_outline') or []
        if len(a) < 2 or not b:
            out.append('outline missing: one line per paragraph or beat, before and after')
        elif [x.strip().lower() for x in a] == [x.strip().lower() for x in b]:
            out.append('outline unchanged: the structure pass was not done')
    if difflib.SequenceMatcher(None, draft.lower().split(), final.lower().split(), autojunk=False).ratio() > .85:
        out.append('final is almost the same text as the draft')
    audits = p.get('audits') or {}
    for k in AUDITS:
        if len(str(audits.get(k, '')).split()) < 3:
            out.append(f'audit missing: {k} (say what you found, or why it does not apply)')
    if not 1 <= len(p.get('interventions') or []) <= 2:
        out.append('pick one or two interventions, not more')
    if re.search('[\u2013\u2014]', final):
        out.append('em or en dash in the final')
    extra = unknown(final, facts, p.get('titles') or ())
    if extra:
        out.append('not in the facts: ' + ', '.join(extra))
    return out + scan(final)


def batch_problems(pieces):
    seen, out = {}, []
    for p in pieces:
        start = ' '.join(re.findall(r"[a-z']+", p.get('final', '').lower())[:3])
        if start in seen:
            out.append(f'{p["name"]} and {seen[start]} open the same way: "{start}"')
        seen[start] = p['name']
    return out


def stamp(p, facts, by):
    d = HOME / 'receipts'
    d.mkdir(parents=True, exist_ok=True)
    f = d / (key(p['final']) + '.json')
    f.write_text(json.dumps(dict(p, facts=facts, by=by, at=time.strftime('%Y-%m-%d %H:%M:%S')), ensure_ascii=False, indent=1), 'utf8')
    return f


def passed(text):
    return (HOME / 'receipts' / (key(text) + '.json')).exists()


def session():
    return HOME / 'reading' / (re.sub(r'\W', '', os.environ.get('CLAUDE_CODE_SESSION_ID', 'none')) + '.json')


def read(part):
    missing = [d for d in DOCS if not (SKILLS / d).is_file()]
    if missing:
        print(f'MISSING under {SKILLS}: {", ".join(missing)}')
        if any(d.startswith('un-slop') for d in missing):
            print('un-slop is not bundled here. Install it next to the other skills: ' + INSTALL)
        return 1
    f = session()
    state = json.loads(f.read_text('utf8')) if f.exists() else {}
    if part == 1 or time.time() - state.get('at', 0) > HOURS * 3600:
        f.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
            words = marked(d)
            state = dict(at=time.time(), words=words, text=[x.read_text('utf8') for x in sorted(Path(d).glob('*.md'))])
        f.write_text(json.dumps(state), 'utf8')
    for doc in PARTS[part]:
        print(f'===== {doc}\n{state["text"][DOCS.index(doc)]}\n')


def check(path, words):
    f = session()
    state = json.loads(f.read_text('utf8')) if f.exists() else {}
    if time.time() - state.get('at', 0) > HOURS * 3600 or not words_ok(state.get('words'), words):
        print('REFUSED: read parts 1, 2 and 3 in this session, then give the 12 check words in order.')
        return 1
    data = json.loads(Path(path).read_text('utf8'))
    facts = data['facts']
    if facts.endswith('.txt') and len(facts) < 300:
        facts = (Path(path).parent / facts).read_text('utf8')
    bad = batch_problems(data['pieces'])
    for x in bad:
        print('FAIL ', x)
    for p in data['pieces']:
        found = problems(p, facts)
        bad += found
        print('FAIL ' if found else 'ok   ', p['name'], '| ' + ' | '.join(found) if found else '')
    if bad:
        print('NO RECEIPT')
        return 1
    for p in data['pieces']:
        print('receipt', stamp(p, facts, os.environ.get('CLAUDE_CODE_SESSION_ID', 'cli')).stem[:12], p['name'])
    return 0


def deny(why):
    print(json.dumps(dict(hookSpecificOutput=dict(hookEventName='PreToolUse', permissionDecision='deny', permissionDecisionReason=why))))


def hook():
    e = json.loads(sys.stdin.buffer.read().decode('utf8'))
    i = e.get('tool_input') or {}
    if e.get('tool_name') not in ('Write', 'Edit', 'MultiEdit') or not CAPTION.search(str(i.get('file_path', '')).replace('\\', '/')):
        return
    if e['tool_name'] != 'Write':
        deny('Caption files are not edited in place. Put the change through full_pass.py check, then Write the whole text.')
    elif not passed(i.get('content', '')):
        deny('This caption has no writing-pass receipt. Follow the writing-pass skill: full_pass.py read, then check.')


def main(a):
    if a[:1] == ['read'] and a[1:] and a[1] in '123':
        return read(int(a[1]))
    if a[:1] == ['check'] and '--words' in a:
        return check(a[1], a[a.index('--words') + 1:])
    if a[:1] == ['verify'] and a[1:]:
        ok = passed(Path(a[1]).read_text('utf8'))
        print('passed' if ok else 'NO RECEIPT', a[1])
        return 0 if ok else 1
    if a[:1] == ['hook']:
        return hook()
    print(__doc__)
    return 2


if __name__ == '__main__':
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main(sys.argv[1:]))
