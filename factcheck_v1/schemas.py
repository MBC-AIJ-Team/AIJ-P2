from dataclasses import dataclass
import hashlib,json
@dataclass(frozen=True)
class Result:
    rule_id: str
    status: str
    reason: str
    def __post_init__(self):
        if self.status not in ('pass','hold','error'): raise ValueError('invalid status')
def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
