"""Pure offline policy precheck. Never authenticates or publishes.
Trusted resolver must be server-injected, never supplied in HTTP request.
No production resolver is implemented in this module.
"""
from .schemas import digest
from .rules import RULES

def publication_gate(article, store, trusted_resolver=None):
    reasons=[]
    try:
        version=article['version_id']; blocks=article['blocks']; checks=article['checks']; claims={}
        if article.get('language') not in ('ko','en') or article.get('status')!='pending_review' or article.get('hold_reasons')!=[] or not article.get('article_id'): reasons.append('invalid draft state or unresolved hold')
        block_ids=set()
        if not version or not blocks: raise ValueError('missing content')
        for b in blocks:
            # Conservative exact coverage, including headlines, captions and tables.
            text=b['text']; cs=b['claims']
            if not b.get('block_id') or b['block_id'] in block_ids or b.get('section') not in ('headline','lead','body','limitations','followup','caption','table'): reasons.append('invalid block identity or section')
            block_ids.add(b.get('block_id'))
            if not isinstance(text,str) or not text.strip() or not cs: reasons.append('uncovered block'); continue
            if ' '.join(text.split())!=' '.join(' '.join(c['text'].split()) for c in cs): reasons.append('incomplete claim coverage')
            for c in cs:
                cid=c['claim_id']; ids=c['evidence_ids']
                if not cid or cid in claims: reasons.append('duplicate/missing claim ID')
                claims[cid]=c
                if c.get('status')!='pending_review': reasons.append('claim not ready for review')
                if c['kind'] not in ('fact','interpretation','hypothesis','opinion'): reasons.append('unknown claim type')
                if c['kind']=='fact' and not ids: reasons.append('missing fact evidence')
                if not isinstance(ids,list) or any(not store.evidence(i) for i in ids): reasons.append('invalid evidence')
        if not claims or not any(c['kind']=='fact' for c in claims.values()): reasons.append('no factual claim')
        if set(checks)!=set(claims): reasons.append('claim check coverage mismatch')
        # Fail closed: all 30 must have a trusted disposition for every claim.
        # N/A handling remains server integration work, not a client bypass.
        for cid in claims:
            rs=checks.get(cid,{})
            if set(rs)!=set(RULES) or any(v!='pass' for v in rs.values()): reasons.append('missing/failed/held rules: '+cid)
        snapshot=digest({k:v for k,v in article.items() if k!='snapshot_sha256'})
        if article.get('snapshot_sha256')!=snapshot: reasons.append('snapshot hash mismatch')
        if trusted_resolver is None: reasons.append('trusted authentication/approval resolver unavailable')
        else:
            # Only a trusted server adapter may establish review completeness,
            # authentication, latest approval, and immutable version in one read.
            t=trusted_resolver(version,snapshot)
            if not isinstance(t,dict) or any(t.get(k) is not True for k in ('authenticated_human','authorized','latest_approval','coverage_reviewed','rules_reviewed','no_unresolved_hold','no_postapproval_edit')) or t.get('decision')!='approve' or t.get('latest_version_id')!=version or t.get('approved_snapshot_sha256')!=snapshot: reasons.append('trusted approval/version/review not established')
    except Exception as exc:
        reasons.append('invalid or unavailable verification input: '+type(exc).__name__)
    return {'eligible':not reasons,'published':False,'reasons':reasons}
