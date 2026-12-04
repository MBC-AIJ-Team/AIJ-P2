"""Conservative normalization of quantities in a claim and its cited excerpt."""

import re
import unicodedata
from decimal import Decimal


SMALL = dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(20)))
TENS = dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))
SCALES = {'hundred': 100, 'thousand': 1000, 'million': 1000000, 'billion': 1000000000}
ENGLISH = SMALL | TENS | SCALES
SINO = dict(zip('영일이삼사오육칠팔구', range(10)))
NATIVE = {'한': 1, '하나': 1, '두': 2, '둘': 2, '세': 3, '셋': 3, '네': 4, '넷': 4, '다섯': 5, '여섯': 6, '일곱': 7, '여덟': 8, '아홉': 9, '열': 10, '스무': 20, '스물': 20}
UNIT_PATTERNS = {
    'percent': r'%|퍼센트|percent(?:age)?(?![a-z])',
    'year': r'년|years?(?![a-z])', 'month': r'개월|달|months?(?![a-z])',
    'km': r'킬로미터|km(?![a-z])|kilomet(?:er|re)s?(?![a-z])',
    'm': r'미터|m(?![a-z])|met(?:er|re)s?(?![a-z])',
    'mile': r'마일|mi(?![a-z])|miles?(?![a-z])',
    'hours': r'시간|hours?(?![a-z])', 'minutes': r'분(?!기)|minutes?(?![a-z])',
    'people': r'명|people(?![a-z])|persons?(?![a-z])',
    'count': r'건|개|곳|items?(?![a-z])|cases?(?![a-z])',
    'mountains': r'산(?:의|이|을|를|은|에|\b)|mountains?(?![a-z])',
    'services': r'서비스|services?(?![a-z])',
}
UNIT = re.compile('|'.join(f'(?P<{key}>{value})' for key, value in UNIT_PATTERNS.items()))
EN_SMALL = '(?:' + '|'.join(SMALL) + ')'
EN_ONES = '(?:' + '|'.join(tuple(SMALL)[1:10]) + ')'
EN_TENS = '(?:' + '|'.join(TENS) + ')'
EN_REST = rf'(?:{EN_TENS}(?:[ -]+{EN_ONES})?|{EN_SMALL})'
EN_GROUP = rf'(?:{EN_ONES}[ -]+hundred(?:[ -]+(?:and[ -]+)?{EN_REST})?|{EN_REST})'
ARABIC = r'(?<![a-z0-9])[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d|\.\d)'
EN_DIGIT = '(?:' + '|'.join(tuple(SMALL)[:10]) + ')'
EN_NUMBER = rf'\b(?:minus[ -]+)?(?:{EN_GROUP}[ -]+billion(?:[ -]+(?:and[ -]+)?{EN_GROUP}[ -]+million)?(?:[ -]+(?:and[ -]+)?{EN_GROUP}[ -]+thousand)?(?:[ -]+(?:and[ -]+)?{EN_GROUP})?|{EN_GROUP}[ -]+million(?:[ -]+(?:and[ -]+)?{EN_GROUP}[ -]+thousand)?(?:[ -]+(?:and[ -]+)?{EN_GROUP})?|{EN_GROUP}[ -]+thousand(?:[ -]+(?:and[ -]+)?{EN_GROUP})?|{EN_GROUP})(?:[ -]+point(?:[ -]+{EN_DIGIT})+)?\b'
KO_NUMBER = r'(?<![가-힣])(?:[영일이삼사오육칠팔구십백천만억]+(?:점[영일이삼사오육칠팔구]+)?|' + '|'.join(NATIVE) + r')'
QUANTITY = re.compile(rf'(?P<arabic>{ARABIC})|(?P<english>{EN_NUMBER})|(?P<korean>{KO_NUMBER})(?=\s*(?:[년달분명건개곳%]|산(?:의|이|을|를|은|에|\b)|서비스|개월|시간|킬로미터|미터|마일|퍼센트))')
RATIO = re.compile(rf'(?<![\w.])({ARABIC}|{EN_NUMBER})\s*(?::|/|\bin\b|\bout of\b)\s*({ARABIC}|{EN_NUMBER})(?![\w%]|\.\d)')
SPOKEN_YEAR = re.compile(rf'\b(in|since|during|year)\s+(ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\s+({EN_TENS}(?:[ -]+{EN_ONES})?|oh[ -]+{EN_ONES})\b')


def english_value(phrase):
    whole, _, fraction = phrase.replace('-', ' ').partition(' point ')
    words = whole.split()
    sign = -1 if words[0] == 'minus' else 1
    total = group = 0
    for word in words:
        if word in SMALL or word in TENS:
            group += ENGLISH[word]
        elif word == 'hundred':
            group = (group or 1) * 100
        elif word in SCALES:
            total += (group or 1) * SCALES[word]
            group = 0
    decimals = Decimal('0.' + ''.join(str(SMALL[word]) for word in fraction.split())) if fraction else 0
    return sign * (total + group + decimals)


def korean_value(phrase):
    if phrase in NATIVE:
        return NATIVE[phrase]
    if '점' in phrase:
        whole, fraction = phrase.split('점', 1)
        return korean_value(whole) + Decimal('0.' + ''.join(str(SINO[char]) for char in fraction))
    total = group = digit = 0
    for char in phrase:
        if char in SINO:
            digit = SINO[char]
        elif char in '십백천':
            group += (digit or 1) * {'십': 10, '백': 100, '천': 1000}[char]
            digit = 0
        else:
            total += (group + digit or 1) * {'만': 10000, '억': 100000000}[char]
            group = digit = 0
    return total + group + digit


def quantities(text):
    """Return (value, unit) pairs; episode identifiers are handled by the caller."""
    normalized = unicodedata.normalize('NFKC', text).casefold()
    normalized = SPOKEN_YEAR.sub(lambda m: f'{m[1]} {100 * ENGLISH[m[2]] + english_value(m[3])}', normalized)
    result = {
        (tuple(Decimal(value.replace(',', '').replace('−', '-')) if re.fullmatch(ARABIC,value) else english_value(value) for value in match.groups()), 'ratio')
        for match in RATIO.finditer(normalized)
    }
    normalized = RATIO.sub(' ',normalized)
    for match in QUANTITY.finditer(normalized):
        tail = normalized[match.end():].lstrip()
        unit = UNIT.match(tail)
        value = match[0]
        if match.lastgroup == 'arabic':
            value = Decimal(value.replace(',', '').replace('−', '-'))
        elif match.lastgroup == 'english':
            if value == 'one' and not unit and re.match(r'of\b', tail):
                continue
            value = english_value(value)
        else:
            if not unit:
                continue
            value = korean_value(value)
        unit_name = unit.lastgroup if unit else None
        before = normalized[:match.start()]
        if unit_name is None and 1000<=value<=2999 and re.search(r'\b(?:in|since|during|year)\s*$',before):
            unit_name = 'year'
        result.add((value, unit_name))
    return result


def listed_items(text):
    """Read a complete, explicit colon-delimited list of distinct names."""
    if ':' not in text:
        return ()
    lead, tail = text.split(':', 1)
    if '\n' in lead:
        return ()
    if '\n' in tail.strip():
        bullets = [re.fullmatch(r'\s*(?:[-*•]|\d+[.)])\s+(.+)', line) for line in tail.strip().splitlines()]
        if not all(bullets):
            return ()
        parts = [bullet[1] for bullet in bullets]
    else:
        parts = re.split(r'\s*[,;·]\s*(?:and\s+)?|\s+(?:and|및|그리고)\s+', tail.strip().rstrip('.。'), flags=re.I)
    items = tuple(' '.join(part.casefold().split()) for part in parts)
    valid = all(re.fullmatch(r"[A-Za-z가-힣][A-Za-z가-힣 '\-]{0,45}", item) and len(item.split())<=4 for item in items)
    return items if valid and 2<=len(items)<=12 and len(set(items))==len(items) else ()


def supports_numbers(claim, excerpt, context=''):
    asserted = quantities(claim)
    supported = quantities(excerpt)
    listing = excerpt
    items = listed_items(listing)
    if not items and excerpt in context:
        for line in context.splitlines():
            names = listed_items(line)
            if excerpt in line and names and all(re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',excerpt.casefold()) for name in names):
                listing,items = line,names
                break
    if not items:
        return asserted <= supported
    lead = listing.split(':', 1)[0].casefold().rstrip()
    category = re.search(r'\b[a-z]{3,}s\b$|[가-힣]+$', lead)
    if category:
        declared = quantities(lead)
        if declared and any(value != len(items) for value,_ in declared):
            return False
        normalized_claim = unicodedata.normalize('NFKC', claim).casefold()
        for match in QUANTITY.finditer(normalized_claim):
            tail = normalized_claim[match.end():].lstrip()
            if re.match(re.escape(category[0]) + r'(?!\w)|(?:개|곳|건)(?![가-힣])', tail):
                fact = next(iter(quantities(match[0] + ' ' + tail.split()[0])), None)
                if fact and fact[0] == len(items):
                    supported.add(fact)
    return asserted <= supported
