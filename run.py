"""Audit an ordered set of aligned units against the independent source inventory."""
import json, re, sys
from collections import Counter
from pathlib import Path

def audit(data):
    source = data['source']
    rows = data['rows']
    keys = [r['id'] for r in rows]
    flags = []
    if not keys or list(source) != keys or len(set(keys)) != len(keys):
        flags.append(['coverage/order', list(source), keys])
    changes, clean = [], []
    for row in rows:
        k, new = row['id'], row['text']
        old = source.get(k, '')
        if clean:
            clean.append(row.get('separator', '\n\n'))
        clean.append(new)
        locks = r'\\(?:cite\w*|ref|eqref|label)\{[^{}]*\}|\$[^$\n]+\$|(?<![A-Za-z])(?:[μµmunpkM]?g|[μµmkn]?mol|[μµmkn]?L|[μµcmkn]?m|[μµmunp]?M|Pa|Hz|℃|°C|K|h|min|s)(?:[·/][a-zA-Zμµ]+)?(?![a-zA-Z])'
        if re.findall(r'[<>≤≥=±%‰]',old) != re.findall(r'[<>≤≥=±%‰]',new):
            flags.append([k,'comparison or percentage'])
        if Counter(re.findall(locks,old)) != Counter(re.findall(locks,new)):
            flags.append([k,'units, formula or TeX key'])
        if not old.strip() or not new.strip():
            flags.append([k, 'empty'])
        def tokens(t):
            return Counter(re.findall(r'\[[0-9, –\-]+\]|[<>≤≥±+−-]?\d+(?:[.,]\d+)*(?:[eE][+−-]?\d+)?%?|[α-ωΑ-Ωμ°‰]', t))
        a, b = tokens(old), tokens(new)
        if a != b:
            flags.append([k, 'removed/added', dict(a-b), dict(b-a)])
        elif re.findall(r'\d+(?:[.,]\d+)*',old) != re.findall(r'\d+(?:[.,]\d+)*',new):
            flags.append([k, 'check order and referents'])
        for literal in row.get('protect', []):
            if not old.count(literal) or old.count(literal) != new.count(literal):
                flags.append([k, 'literal', literal])
        for term, target in data.get('terms', {}).items():
            if re.search(r'(?<![a-zA-Z])'+re.escape(term)+r'(?![a-zA-Z])', old) and not re.search(
                    r'(?<![a-zA-Z])'+re.escape(target)+r'(?![a-zA-Z])' if target.isascii() else re.escape(target),new):
                flags.append([k, 'term', term, target])
        if old != new:
            changes.append(dict(id=k, before=old, after=new, kind=row.get('kind'), reason=row.get('why')))
            if not row.get('why') or not row.get('kind'):
                flags.append([k, 'missing rationale'])
        for label,pattern in [
            ('scope',r'\b(?:only|all|some|each|every|at least|at most|except|unless|if|in this cohort|under these conditions)\b|仅|至少|至多|所有|部分|均|分别|除外'),
            ('modality',r'\b(?:may|might|can|could|likely|possibly|must|should|suggest\w*|indicat\w*|show\w*|demonstrat\w*|prov(?:e|ed|es|ing))\b|可能|提示|表明|证明|推测'),
            ('negation',r"\b(?:no|not|never|without|cannot|neither|nor|non-significant|nonsignificant)\b|未|不|无"),
            ('relation',r'\b(?:caus\w*|leads? to|led to|associat\w*|correlat\w*|higher|lower|increase\w*|decrease\w*|significant\w*)\b|导致|相关|显著|上升|下降|升高|降低'),
            ('reference',r'(?:\b(?:fig(?:ure)?s?|tables?|eqs?)\.?|[图表])\s*\(?[a-z]?\d+[a-z]?\)?|\b(?:19|20)\d{2}[a-z]\b')]:
            if re.findall(pattern,old.casefold()) != re.findall(pattern,new.casefold()):
                flags.append([k,label])
    return dict(flags=flags, changes=changes, text=''.join(clean))

if __name__ == '__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))), ensure_ascii=False, indent=2))
