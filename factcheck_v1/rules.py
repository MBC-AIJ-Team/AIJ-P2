"""Exact STEP 4 identifiers; PASS is scoped to the individual check."""
from .schemas import Result
RULES = {'FC01': '근거 ID 존재', 'FC02': '출처 원본 해시', 'FC03': '문서 버전 일치', 'FC04': '원문 위치 일치', 'FC05': '인용문 정확성', 'FC06': '주장과 근거 함의', 'FC07': '숫자 일치', 'FC08': '단위 일치', 'FC09': '기준 기간 일치', 'FC10': '지역 일치', 'FC11': '표본 수 일치', 'FC12': '분모 일치', 'FC13': '지표 정의 일치', 'FC14': '반올림 허용 범위', 'FC15': '산식 재계산', 'FC16': '합계 차이 보존', 'FC17': '결측과 0 구분', 'FC18': '중복 지표 제거', 'FC19': '채널/영상 집계 구분', 'FC20': '영상/EP 분석 단위', 'FC21': '언어와 국적 구분', 'FC22': '관측 기간 및 표본 차이', 'FC23': '이상값 및 민감도', 'FC24': '통계 유의성/효과 크기', 'FC25': '상관과 인과 구분', 'FC26': '공식 조사 모집단 한계', 'FC27': '독립 출처 교차검증', 'FC28': '사실과 의견 구분', 'FC29': '시장 수요·수익 추정 표시', 'FC30': '최신 승인 버전 및 정정 추적'}
DETERMINISTIC = {"FC01","FC02","FC03","FC04","FC05","FC07","FC08","FC09","FC10","FC11","FC12","FC13","FC14","FC15","FC17"}
PARTIAL = {"FC16","FC18","FC19","FC20","FC21","FC22","FC23","FC24","FC25","FC26","FC29"}
SEMANTIC = {"FC06","FC28"}
HUMAN = {"FC27","FC30"}
def pending(rule_id):
    if rule_id not in RULES: raise ValueError("unknown rule")
    return Result(rule_id, "hold", "No sufficient executed check; trusted review required")
