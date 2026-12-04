from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from .schemas import Result
# Closed mapping; no caller-provided SQL identifiers.
METRICS={'views':'count','engaged_views':'count','average_view_duration_seconds':'s','average_percentage_viewed_pct':'%','watch_time_hours':'h','duration_seconds':'s','impressions':'count','impressions_ctr_pct':'%','subscribers':'count'}
def dec(x):
    if x is None or isinstance(x,bool): raise ValueError('missing or invalid number')
    v=Decimal(str(x));
    if not v.is_finite(): raise ValueError('nonfinite')
    return v
def compare(rule,given,actual):
    return Result(rule,'hold' if given is None or actual is None else 'pass' if given==actual else 'error','exact structured field comparison')
def numeric(store,eid,field,value,unit,*,period=None,region=None,sample_size=None,denominator=None,definition=None):
    e=store.evidence(eid); actual=None; expected_unit=None; meta={}
    if e and e['metric_id'] and field in METRICS:
        m=store.row('SELECT m.*,v.duration_seconds FROM video_metrics m JOIN videos v ON v.video_id=m.video_id WHERE metric_id=?',(e['metric_id'],))
        if m:
            actual=m[field]; expected_unit=METRICS[field]; meta={'period':m['observation_start']+'..'+m['observation_end'],'definition':field}
    elif e and e['stat_id'] and field=='value':
        m=store.row('SELECT * FROM public_statistics WHERE stat_id=?',(e['stat_id'],))
        if m: actual=m['value']; expected_unit=m['unit']; meta={'period':m['period'],'region':m['region'],'sample_size':m['sample_size'],'denominator':m['denominator_note'],'definition':m['indicator']}
    try: r=compare('FC07',dec(value),dec(actual))
    except (ValueError,InvalidOperation): r=Result('FC07','hold','missing or invalid numeric field')
    out=[r,compare('FC08',unit,expected_unit)]
    for rid,k,v in [('FC09','period',period),('FC10','region',region),('FC11','sample_size',sample_size),('FC12','denominator',denominator),('FC13','definition',definition)]: out.append(compare(rid,v,meta.get(k)))
    out.append(Result('FC17','error' if actual is None and value==0 else 'hold' if actual is None or value is None else 'pass','missing is not zero; registered field only'))
    return out

def rounding(value,actual,places):
    try:
        if type(places) is not int or not 0<=places<=8: raise ValueError()
        return compare('FC14',dec(value),dec(actual).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP))
    except (ValueError,InvalidOperation): return Result('FC14','hold','invalid precision or value')
def ratio(value,numerator,denominator,places=2):
    try:
        n,d=dec(numerator),dec(denominator)
        if d<=0 or n<0 or n>d or type(places) is not int or not 0<=places<=8: raise ValueError()
        r=rounding(value,n/d*100,places); return Result('FC15',r.status,'percentage arithmetic only; operands must be independently verified')
    except (ValueError,InvalidOperation): return Result('FC15','hold','invalid denominator or operands')
