"""Offline shape/coverage/completion gates. Not proof of genuine LMS activity."""
import argparse, json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SCOPE = json.loads((ROOT / 'references/scope.json').read_text())
ALLOWED = {(c['tab'], c['class_code'], c['course_code']) for c in SCOPE['courses']}
SESSIONS = range(SCOPE['session_range'][0], SCOPE['session_range'][1]+1)
EXPECTED = {(t,c,s) for t,c,_ in ALLOWED for s in SESSIONS}
TYPES = {'Lecture Notes','Slide','Video','Assessment','Forum','Supporting Material'}
STATUSES = {'DISCOVERED','PREPARED','AWAITING_STUDENT','VERIFIED','BLOCKED','NOT_AVAILABLE','RECONCILE_REQUIRED'}
CAT = {'INVENTORIED','EMPTY','UNAVAILABLE','BLOCKED'}

def dt(s):
    if not isinstance(s,str): raise ValueError('timestamp must be a string')
    d=datetime.fromisoformat(s)
    if d.utcoffset() is None: raise ValueError('timezone required')
    return d

def nonempty(x): return isinstance(x,str) and bool(x.strip())

def validate(data, require_coverage=False, require_complete=False):
    e=[]; ids=set(); keys=set(); coverage={}; counted={}
    if not isinstance(data,dict): return ['ledger must be object']
    if data.get('schema_version')!=2: e.append('schema version must be 2')
    if data.get('period_id')!=SCOPE['period_id']: e.append('wrong period')
    if type(data.get('live_access_verified')) is not bool: e.append('live_access_verified must be boolean')
    for f in ('coverage','activities','blockers'):
        if not isinstance(data.get(f),list): e.append(f'{f} must be array')
    if e: return e
    for row in data['coverage']:
        if not isinstance(row,dict): e.append('coverage row must be object'); continue
        t,c,s=(row.get(k) for k in ('tab','class_code','session'))
        if not isinstance(t,str) or not isinstance(c,str) or type(s) is not int: e.append('invalid coverage identity'); continue
        k=t,c,s
        if k not in EXPECTED: e.append(f'out-of-scope coverage {k}')
        if k in coverage: e.append(f'duplicate coverage {k}')
        cats=row.get('categories'); coverage[k]=cats
        if not isinstance(cats,dict) or set(cats)!=TYPES or any(not isinstance(v,str) or v not in CAT for v in cats.values()): e.append(f'{k}: category accounting incomplete')
    for a in data['activities']:
        if not isinstance(a,dict): e.append('activity must be object'); continue
        ident=a.get('id'); source=a.get('source_key'); p=f'activity {ident}'
        for val,seen,label in ((ident,ids,'id'),(source,keys,'source_key')):
            if not nonempty(val) or val in seen: e.append(f'{p}: missing/duplicate {label}')
            else: seen.add(val)
        t,c,code,s,typ=(a.get(k) for k in ('tab','class_code','course_code','session','type'))
        if not all(isinstance(x,str) for x in (t,c,code,typ)) or type(s) is not int: e.append(f'{p}: invalid identity'); continue
        k=t,c,s
        if (t,c,code) not in ALLOWED or s not in SESSIONS or typ not in TYPES: e.append(f'{p}: out of scope/type')
        if k not in coverage or not isinstance(coverage[k],dict) or coverage[k].get(typ)!='INVENTORIED': e.append(f'{p}: no inventoried category')
        counted[k,typ]=counted.get((k,typ),0)+1
        for f in ('title','url','lms_status_raw','next_action'):
            if not nonempty(a.get(f)): e.append(f'{p}: missing {f}')
        status=a.get('status')
        if not isinstance(status,str) or status not in STATUSES: e.append(f'{p}: invalid status')
        for f in ('due_at','session_end_at','raw_deadline','deadline_source','evidence','student_completion_confirmed'):
            if f not in a: e.append(f'{p}: missing {f}')
        for f in ('due_at','session_end_at'):
            if a.get(f) is not None:
                try: dt(a[f])
                except (ValueError,TypeError): e.append(f'{p}: invalid {f}')
        ds=a.get('deadline_source')
        if ds not in ('ITEM','SESSION','UNKNOWN') or (ds=='ITEM' and not a.get('due_at')) or (ds=='SESSION' and (not a.get('session_end_at') or a.get('due_at'))) or (ds=='UNKNOWN' and (a.get('due_at') or a.get('session_end_at'))): e.append(f'{p}: inconsistent deadline provenance')
        if ds in ('ITEM','SESSION') and not nonempty(a.get('raw_deadline')): e.append(f'{p}: missing raw deadline')
        evidence=a.get('evidence')
        if type(a.get('student_completion_confirmed')) is not bool or not isinstance(evidence,list): e.append(f'{p}: invalid evidence fields')
        good=False
        for ev in evidence if isinstance(evidence,list) else []:
            if not isinstance(ev,dict) or not all(nonempty(ev.get(x)) for x in ('kind','item_id','observed_at','observed_state','reference')): e.append(f'{p}: malformed evidence'); continue
            try: dt(ev['observed_at'])
            except (ValueError,TypeError): e.append(f'{p}: invalid evidence time'); continue
            if (ev['kind']=='ITEM_UI' and ev['item_id']==ident
                    and ev['observed_state']==a.get('lms_status_raw')
                    and ev.get('completion_observed') is True): good=True
        if status=='VERIFIED' and (not good or a.get('student_completion_confirmed') is not True or data.get('live_access_verified') is not True): e.append(f'{p}: verification prerequisites absent')
    for k,cats in coverage.items():
        if isinstance(cats,dict):
            for typ,state in cats.items():
                if state=='INVENTORIED' and not counted.get((k,typ)): e.append(f'{k}/{typ}: no activity')
    if require_coverage or require_complete:
        if set(coverage)!=EXPECTED: e.append('coverage gate: missing expected class/session pairs')
        if not nonempty(data.get('run_id')): e.append('coverage gate: missing run_id')
    if require_complete:
        if data.get('live_access_verified') is not True or data['blockers']: e.append('completion gate: live access/blockers')
        if not data['activities']: e.append('completion gate: no actual activities')
        if any(not isinstance(a,dict) or a.get('status')!='VERIFIED' for a in data['activities']): e.append('completion gate: unverified items')
        if any(not isinstance(c,dict) or any(v not in ('INVENTORIED','EMPTY') for v in c.values()) for c in coverage.values()): e.append('completion gate: unresolved categories')
    return e

def schedule(data, now):
    """Earliest deadline first; unknown last. Caller validates data first."""
    def key(a):
        raw=a.get('due_at') or a.get('session_end_at')
        d=dt(raw) if raw else datetime.max.replace(tzinfo=timezone.utc)
        return d, a['source_key']
    out=[]
    for a in sorted((a for a in data['activities'] if a['status'] not in ('VERIFIED','NOT_AVAILABLE')),key=key):
        raw=a.get('due_at') or a.get('session_end_at'); d=dt(raw) if raw else None
        bucket='UNKNOWN' if d is None else 'OVERDUE' if d<now else 'PRIORITY' if d<=dt(SCOPE['deadline_priority_through']) else 'LATER'
        out.append({'id':a['id'],'bucket':bucket,'deadline':raw,'status':a['status']})
    return out

def checkpoint(path,data):
    """Atomic single-writer checkpoint; rejects invalid structure."""
    errors=validate(data)
    if errors: raise ValueError('; '.join(errors))
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.ledger-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,indent=2,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('path',nargs='?',default=ROOT/'templates/ledger.json'); p.add_argument('--require-coverage',action='store_true'); p.add_argument('--require-complete',action='store_true'); p.add_argument('--schedule',action='store_true'); args=p.parse_args()
    try: data=json.loads(Path(args.path).read_text()); errors=validate(data,args.require_coverage,args.require_complete)
    except (ValueError,OSError) as ex: p.exit(1,f'{ex}\n')
    if errors: p.exit(1,'\n'.join(errors)+'\n')
    gate='COMPLETION STRUCTURE' if args.require_complete else 'COVERAGE STRUCTURE' if args.require_coverage else 'SHAPE ONLY'
    print(f'{gate} PASS: {len(data["activities"])} activities, {len(data["coverage"])}/{len(EXPECTED)} pairs. Not proof of live completion.')
    if args.schedule: print(json.dumps(schedule(data,datetime.now(timezone.utc)),indent=2))
