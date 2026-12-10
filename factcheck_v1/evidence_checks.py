from pathlib import Path
from contextlib import closing
from io import BytesIO
import os
import sqlite3, hashlib, re
from unicodedata import normalize
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile
from .schemas import Result
BASE_SHA='fa165db4676b5dd123a8df232674bdeb5c6fd7d3088f9a19488603af76bf385e'
WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
DOCX_ARCHIVE = 'WHY_KOREA_EP001-100.zip'


def filehash(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def docx_paragraph_text(paragraph):
    separators = {WORD + 'br': '\n', WORD + 'tab': '\t'}
    return ''.join(node.text or '' if node.tag == WORD + 't' else separators.get(node.tag, '')
                   for node in paragraph.iter())


def verify_docx(root, source, locator, excerpt):
    path = (root / (source['raw_path'] or '')).resolve()
    if not path.is_relative_to(root):
        return 'hold', 'original path outside root'
    try:
        if path.is_file():
            data = path.read_bytes()
        else:
            archive, marker, member = source['uri'].partition('#')
            if archive != DOCX_ARCHIVE or not marker or not member.lower().endswith('.docx'):
                return 'hold', 'original DOCX archive member is not registered'
            configured = os.environ.get('AIJP2_V23_DOCX_ZIP')
            paths = ([Path(configured)] if configured else
                     [root / 'data/raw' / archive, root.parent / archive])
            original = next((candidate for candidate in paths if candidate.is_file()), None)
            if original is None:
                return 'hold', 'original DOCX ZIP unavailable'
            with ZipFile(original, 'r') as bundle:
                data = bundle.read(member)
        if hashlib.sha256(data).hexdigest() != source['sha256']:
            return 'error', 'registered DOCX bytes changed'
        with ZipFile(BytesIO(data), 'r') as docx:
            body = ElementTree.fromstring(docx.read('word/document.xml')).find(WORD + 'body')
        if body is None or not excerpt:
            return 'hold', 'original paragraph range or excerpt unavailable'
        span = re.fullmatch(r'P(\d+)(?:\.\.P(\d+))?', locator or '')
        cell = re.fullmatch(r'T(\d+)R(\d+)C(\d+)', locator or '')
        if span:
            paragraphs = body.findall(WORD + 'p')
            start, end = int(span[1]), int(span[2] or span[1])
            if not 1 <= start <= end <= len(paragraphs):
                return 'error', 'registered DOCX paragraph range is invalid'
            paragraphs = paragraphs[start - 1:end]
        elif cell:
            element = body
            for index, tag in zip(map(int, cell.groups()), ('tbl', 'tr', 'tc')):
                children = element.findall(WORD + tag)
                if not 1 <= index <= len(children):
                    return 'error', 'registered DOCX cell is invalid'
                element = children[index - 1]
            paragraphs = list(element.iter(WORD + 'p'))
        else:
            return 'hold', 'original DOCX locator is unsupported'

        def canonical(value):
            return ' '.join(normalize('NFKC', value).split())

        needle = canonical(excerpt)
        if not needle or needle not in canonical(' '.join(map(docx_paragraph_text, paragraphs))):
            return 'error', 'registered excerpt differs at the DOCX paragraph range'
        return 'pass', 'original DOCX bytes and paragraph text compared'
    except KeyError:
        return 'hold', 'original DOCX member unavailable'
    except (BadZipFile, ElementTree.ParseError, RuntimeError):
        return 'error', 'original DOCX or ZIP could not be decoded'
    except OSError:
        return 'hold', 'original DOCX could not be read'


class EvidenceStore:
    def __init__(self, db, root, expected_sha=BASE_SHA):
        self.db=Path(db).resolve(); self.root=Path(root).resolve()
        if filehash(self.db)!=expected_sha: raise ValueError('baseline hash mismatch')
        self.expected_sha=expected_sha
    def row(self, sql, args):
        with closing(sqlite3.connect(self.db.as_uri()+'?mode=ro&immutable=1',uri=True)) as c:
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
        elif s['kind']=='docx': status, reason = verify_docx(self.root, s, e['locator'], e['excerpt'])
        else:
            p=(self.root/(s['raw_path'] or '')).resolve()
            if not p.is_relative_to(self.root) or not p.is_file(): status='hold'; reason='original bytes unavailable or outside root'
            elif filehash(p)!=source_sha: status='error'; reason='registered bytes changed'
            elif s['kind']=='official_fact_register': status='hold'; reason='authored fact record hash verified; publisher original bytes not retained'
            else: status='pass'; reason='original bytes compared'
        out.append(Result('FC02',status,reason))
        did=e['document_id']
        if not did and e['stat_id']:
            for table in ('public_pdf_provenance','public_statistics_volume_provenance'):
                x=self.row('SELECT document_id FROM '+table+' WHERE stat_id=?',(e['stat_id'],))
                if x: did=x['document_id']; break
        d=self.row('SELECT version FROM documents WHERE document_id=?',(did,)) if did else None
        for rid,given,actual in [('FC03',version,d['version'] if d else None),('FC04',locator,e['locator'])]:
            out.append(Result(rid,'hold' if given is None or actual is None else 'pass' if given==actual else 'error','document registry comparison' if rid=='FC03' else 'exact registered locator comparison'))
        if e['kind']=='authored_official_fact':
            out.append(Result('FC05','hold','authored fact statement; not a publisher quotation'))
        else:
            out.append(Result('FC05','hold' if not quote or not e['excerpt'] else 'pass' if quote in e['excerpt'] else 'error','literal baseline excerpt comparison; not independent source verification'))
        return out
