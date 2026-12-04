from pathlib import Path
import sqlite3, hashlib, re
from .schemas import Result
BASE_SHA='fa165db4676b5dd123a8df232674bdeb5c6fd7d3088f9a19488603af76bf385e'
def filehash(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
class EvidenceStore:
    def __init__(self, db, root, expected_sha=BASE_SHA):
        self.db=Path(db).resolve(); self.root=Path(root).resolve()
        if filehash(self.db)!=expected_sha: raise ValueError('baseline hash mismatch')
    def row(self, sql, args):
        with sqlite3.connect(self.db.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
            c.row_factory=sqlite3.Row; r=c.execute(sql,args).fetchone(); return dict(r) if r else None
    def evidence(self,eid):
        if not isinstance(eid,str) or not re.fullmatch(r'EVD-\d{6}',eid): return None
        return self.row('SELECT * FROM evidence WHERE evidence_id=?',(eid,))
    def check(self,eid,*,source_sha=None,version=None,locator=None,quote=None):
        e=self.evidence(eid)
        if not e: return [Result('FC01','error','unknown evidence ID')]
        out=[Result('FC01','pass','baseline ID exists; not factual entailment')]
        s=self.row('SELECT * FROM sources WHERE source_id=?',(e['source_id'],))
        if not s or not s['sha256'] or source_sha is None: status='hold'; reason='source or declared hash missing'
        elif source_sha!=s['sha256']: status='error'; reason='declared hash differs from registry'
        else:
            p=(self.root/(s['raw_path'] or '')).resolve()
            if not p.is_relative_to(self.root) or not p.is_file(): status='hold'; reason='original bytes unavailable or outside root'
            else: status='pass' if filehash(p)==source_sha else 'error'; reason='original bytes compared'
        out.append(Result('FC02',status,reason))
        did=e['document_id']
        if not did and e['stat_id']:
            for table in ('public_pdf_provenance','public_statistics_volume_provenance'):
                x=self.row('SELECT document_id FROM '+table+' WHERE stat_id=?',(e['stat_id'],))
                if x: did=x['document_id']; break
        d=self.row('SELECT version FROM documents WHERE document_id=?',(did,)) if did else None
        for rid,given,actual in [('FC03',version,d['version'] if d else None),('FC04',locator,e['locator'])]:
            out.append(Result(rid,'hold' if given is None or actual is None else 'pass' if given==actual else 'error','document registry comparison' if rid=='FC03' else 'exact registered locator comparison'))
        out.append(Result('FC05','hold' if not quote or not e['excerpt'] else 'pass' if quote in e['excerpt'] else 'error','literal baseline excerpt comparison; not independent source verification'))
        return out
