"""Acceptance checks for full_pass.py."""
import copy,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import full_pass as fp
A={k:'checked, nothing to change here' for k in ('theme','tidiness','emotion','specificity','reader','shape')}
FACTS='Beginners pottery is Monday, Wednesday and Friday, 7 to 8 PM. Clay Studio, Old Town, Riverton. Demo class is free. First lesson: how to sit at the wheel.'
GOOD=dict(name='t',reader='an adult who keeps putting it off',
 draft='Starting pottery can feel like a big step. Clay Studio is a workshop in Riverton. The first lesson is how to sit at the wheel, which makes the first evening easier. Classes run Monday, Wednesday and Friday from 7 to 8 PM. A demo class is free so you can try it and see how it feels.',
 draft_outline=['fear','studio','first lesson','times','demo'],
 voice='The first lesson is how to sit at the wheel. Classes are Monday, Wednesday and Friday, 7 to 8 PM. The demo is free.',
 structure='You might be the newest person in the room. The first lesson is how to sit at the wheel. Monday, Wednesday and Friday, 7 to 8 PM at Clay Studio. The demo is free.',
 final="You might be the newest person in the room. Somebody always is. The first lesson is how to sit at the wheel, so be bad at sitting for an evening. Monday, Wednesday and Friday, 7 to 8 PM, at Clay Studio in Riverton. The demo class is free.",
 final_outline=['newest in the room','sit','times and demo'],audits=A,interventions=['outcome first'])
class T(unittest.TestCase):
    def bad(self,word,**kw):
        p=copy.deepcopy(GOOD);p.update(kw)
        self.assertTrue(any(word in x for x in fp.problems(p,FACTS)),fp.problems(p,FACTS))
    def test_good(self): self.assertEqual(fp.problems(GOOD,FACTS),[])
    def test_same_outline(self): self.bad('outline',final_outline=GOOD['draft_outline'])
    def test_missing_stage(self): self.bad('voice',voice='')
    def test_untouched_text(self): self.bad('same',final=GOOD['draft'])
    def test_invented_number(self): self.bad('45',final=GOOD['final']+' It takes 45 minutes.')
    def test_invented_name(self): self.bad('Bilal',final=GOOD['final']+' Ask for Bilal there.')
    def test_dash(self): self.bad('dash',final=GOOD['final']+' Come \u2014 now.')
    def test_scanner(self): self.bad('copy_scan',final=GOOD['final']+' Unlock your potential and supercharge your game.')
    def test_hidden(self): self.bad('hidden',final=GOOD['final'].replace('room','ro\u200bom'))
    def test_audit_missing(self): self.bad('audit',audits={'theme':'x'})
    def test_too_many_moves(self): self.bad('intervention',interventions=['a','b','c'])
    def test_words(self):
        with tempfile.TemporaryDirectory() as d:
            w=fp.marked(d); txt=''.join(f.read_text('utf8') for f in Path(d).glob('*.md'))
            self.assertEqual(len(w),12)
            for x in w: self.assertEqual(txt.count(x),1)
            self.assertTrue(fp.words_ok(w,w)); self.assertFalse(fp.words_ok(w,w[:-1])); self.assertFalse(fp.words_ok(w,w[:-1]+['zzzzzz']))
    def test_batch_same_opening(self):
        q=copy.deepcopy(GOOD);q['name']='u'
        self.assertTrue(any('open' in x for x in fp.batch_problems([GOOD,q])))
    def cli(self,home,*a,**kw):
        e=dict(os.environ,WRITING_PASS_HOME=home,CLAUDE_CODE_SESSION_ID='test')
        return subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'full_pass.py'),*a],env=e,capture_output=True,text=True,encoding='utf8',**kw)
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as h:
            j=Path(h)/'p.json';j.write_text(json.dumps({'facts':FACTS,'pieces':[GOOD]}),'utf8')
            self.assertNotEqual(self.cli(h,'check',str(j),'--words','a').returncode,0)
            out=''.join(self.cli(h,'read',str(n)).stdout for n in (1,2,3))
            import re
            w=re.findall(r'\[check word: (\w+)\]',out);self.assertEqual(len(w),12)
            r=self.cli(h,'check',str(j),'--words',*w);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            f=Path(h)/'c.txt';f.write_text(GOOD['final']+'\r\n','utf8')
            self.assertEqual(self.cli(h,'verify',str(f)).returncode,0)
            f.write_text(GOOD['final']+' Extra.','utf8');self.assertEqual(self.cli(h,'verify',str(f)).returncode,1)
    def test_hook(self):
        with tempfile.TemporaryDirectory() as h:
            def go(tool,inp): return self.cli(h,'hook',input=json.dumps(dict(tool_name=tool,tool_input=inp))).stdout
            P='C:/work/my project/captions/a.txt'
            self.assertIn('deny',go('Write',dict(file_path=P,content='Hello there')))
            self.assertIn('deny',go('Edit',dict(file_path=P.replace('/','\\'),old_string='a',new_string='b')))
            self.assertEqual(go('Write',dict(file_path='C:/work/notes.txt',content='Hello')).strip(),'')
            self.assertEqual(go('Write',dict(file_path='C:/work/captions/a.json',content='Hello')).strip(),'')
class Added(unittest.TestCase):
    '''Words that are not names.'''
    def test_dm_and_titles(self):
        self.assertEqual(fp.unknown('Send a DM now. Test it against She talks here.','x',['She talks here']),[])
        self.assertEqual(fp.unknown('Test it against She talks to Bilal.','x',['She talks to Bilal']),['Bilal'])
class VoiceDoc(unittest.TestCase):
    def test_own_guide_wins(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(fp.voice_doc(Path(d)),'voice-guide/SKILL.md')
            (Path(d)/'human-writing').mkdir();(Path(d)/'human-writing/SKILL.md').write_text('x','utf8')
            self.assertEqual(fp.voice_doc(Path(d)),'human-writing/SKILL.md')
if __name__=='__main__':unittest.main()
