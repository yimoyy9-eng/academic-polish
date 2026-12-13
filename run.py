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
        clean.append(new)
        if not old.strip() or not new.strip():
            flags.append([k, 'empty'])
        def tokens(t):
            return Counter(re.findall(r'\[[0-9, –\-]+\]|[<>≤≥±+−-]?\d+(?:[.,]\d+)*(?:[eE][+−-]?\d+)?%?|[α-ωΑ-Ωμ°‰]', t))
        a, b = tokens(old), tokens(new)
        if a != b:
            flags.append([k, 'removed/added', dict(a-b), dict(b-a)])
        for literal in row.get('protect', []):
            if not old.count(literal) or old.count(literal) != new.count(literal):
                flags.append([k, 'literal', literal])
        for term, target in data.get('terms', {}).items():
            if re.search(r'(?<![a-zA-Z])'+re.escape(term)+r'(?![a-zA-Z])', old) and target not in new:
                flags.append([k, 'term', term, target])
        if old != new:
            changes.append(dict(id=k, before=old, after=new, kind=row.get('kind'), reason=row.get('why')))
            if not row.get('why') or not row.get('kind'):
                flags.append([k, 'missing rationale'])
        for pattern in [r'\b(?:may|might|could|likely|possibly|suggests?|appear[s]?)\b|可能|提示',
                        r"\b(?:no|not|never|without|cannot)\b|未|不|无", r'\b(?:cause[sd]?|prove[sd]?|leads? to)\b|导致|证明']:
            if bool(re.search(pattern, old, re.I)) != bool(re.search(pattern, new, re.I)):
                flags.append([k, 'modality/negation/causation'])
    return dict(flags=flags, changes=changes, text='\n\n'.join(clean))

if __name__ == '__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))), ensure_ascii=False, indent=2))
