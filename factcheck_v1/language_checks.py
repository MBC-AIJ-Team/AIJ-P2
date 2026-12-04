import re
from .schemas import Result
PATTERNS={
 'absolute':r'절대|오직|완벽히|무조건|유일하|얼마든지|모든 한국인|하나 없|가장 안전|\b(always|never|only|all Koreans|guaranteed|unique|unlimited)\b',
 'nationality':r'외국인|국적|한국인 시청자|foreign viewers|nationality|Korean viewers',
 'causal':r'때문에|원인|덕분|인해|없애고|잠식하려|\b(caused?|because|leads? to|due to)\b',
 'number':r'\d[\d,.]*\s*(?:%|초|시간|분|만|개|명|seconds?|hours?|minutes?)',
}
def flags(text):
    return {k:[m.group(0) for m in re.finditer(p,text,re.I)] for k,p in PATTERNS.items() if re.search(p,text,re.I)}
def inspect(text):
    f=flags(text)
    return [Result(r,'hold',('review cues: '+str(f.get(k,[]))) if k in f else 'no lexical cue; semantic review still required') for r,k in [('FC06','absolute'),('FC21','nationality'),('FC25','causal'),('FC07','number')]]
