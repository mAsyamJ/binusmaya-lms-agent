import copy,json,tempfile,unittest
from pathlib import Path
from datetime import datetime
from validate_ledger import validate, schedule, checkpoint, EXPECTED, TYPES, ROOT

def empty(): return json.loads((ROOT/'templates/ledger.json').read_text())
def fixture():
    d=empty(); d['run_id']='mock'; d['live_access_verified']=True
    d['coverage']=[dict(tab=t,class_code=c,session=s,categories={x:'EMPTY' for x in TYPES}) for t,c,s in sorted(EXPECTED)]
    r=next(r for r in d['coverage'] if r['class_code']=='ADHA' and r['session']==5); r['categories']['Assessment']='INVENTORIED'
    d['activities']=[dict(id='a',source_key='mock:item-a',tab='LAB',class_code='ADHA',course_code='COSC6042036',session=5,type='Assessment',title='Mock assessment',url='https://lms.binus.ac.id/mock',lms_status_raw='Submitted',next_action='none',status='VERIFIED',due_at='2026-12-14T12:00:00+07:00',session_end_at='2026-12-13T23:59:00+07:00',raw_deadline='mock explicit due',deadline_source='ITEM',student_completion_confirmed=True,evidence=[dict(kind='ITEM_UI',item_id='a',observed_at='2026-12-11T00:00:00+07:00',observed_state='Submitted',completion_observed=True,reference='mock://evidence')])]
    return d
class TestLedger(unittest.TestCase):
    def test_empty_shape(self): self.assertFalse(validate(empty()))
    def test_empty_not_coverage(self): self.assertTrue(validate(empty(),True))
    def test_empty_not_complete(self): self.assertTrue(validate(empty(),require_complete=True))
    def test_complete_mock(self): self.assertFalse(validate(fixture(),require_complete=True))
    def test_scope_cl(self):
        d=fixture(); d['activities'][0]['tab']='CL'; self.assertTrue(validate(d))
    def test_scope_session(self):
        d=fixture(); d['activities'][0]['session']=6; self.assertTrue(validate(d))
    def test_duplicate_source(self):
        d=fixture(); a=copy.deepcopy(d['activities'][0]); a['id']='b'; d['activities'].append(a); self.assertTrue(any('source_key' in x for x in validate(d)))
    def test_missing_category(self):
        d=fixture(); d['coverage'][0]['categories'].pop('Video'); self.assertTrue(validate(d))
    def test_inventoried_without_item(self):
        d=fixture(); d['activities']=[]; self.assertTrue(validate(d))
    def test_no_genuine_confirmation(self):
        d=fixture(); d['activities'][0]['student_completion_confirmed']=False; self.assertTrue(validate(d))
    def test_wrong_item_evidence(self):
        d=fixture(); d['activities'][0]['evidence'][0]['item_id']='other'; self.assertTrue(validate(d))
    def test_aggregate_evidence(self):
        d=fixture(); d['activities'][0]['evidence'][0]['kind']='AGGREGATE'; self.assertTrue(validate(d))
    def test_noncompletion_evidence(self):
        d=fixture(); d['activities'][0]['evidence'][0]['completion_observed']=False; self.assertTrue(validate(d))
    def test_status_mismatch(self):
        d=fixture(); d['activities'][0]['lms_status_raw']='Not Started'; self.assertTrue(validate(d))
    def test_naive_deadline(self):
        d=fixture(); d['activities'][0]['due_at']='2026-12-14T12:00:00'; self.assertTrue(validate(d))
    def test_deadline_priority(self):
        d=fixture(); d['activities'][0]['status']='AWAITING_STUDENT'; result=schedule(d,datetime.fromisoformat('2026-12-11T00:00:00+07:00')); self.assertEqual(result[0]['deadline'],'2026-12-14T12:00:00+07:00'); self.assertEqual(result[0]['bucket'],'PRIORITY')
    def test_blocked_not_complete(self):
        d=fixture(); d['activities'][0]['status']='RECONCILE_REQUIRED'; self.assertTrue(validate(d,require_complete=True))
    def test_atomic_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'ledger.json'; d=fixture(); checkpoint(p,d); self.assertEqual(json.loads(p.read_text()),d); self.assertEqual(list(Path(tmp).iterdir()),[p])
    def test_wrong_root_type(self): self.assertTrue(validate([]))
    def test_malformed_evidence(self):
        d=fixture(); d['activities'][0]['evidence']=['fake']; self.assertTrue(validate(d))
if __name__=='__main__': unittest.main()
