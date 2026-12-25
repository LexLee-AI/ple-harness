"""P1-40 rubric answer contract tests.

Covers:
  1. deterministic parser/validator for `# Criterion conclusions` rows;
  2. direction-reversal guard (met vs cannot/not met/inconclusive/no record);
  3. contract / fix-prompt text and Agent.extract_ledger wiring;
  4. memo block insert/replace keeps C rows alongside A rows (md + docx);
  5. replay of real historical grade.json + rubric-meta fixtures for
     shoring / permission / solar-supp / footing.
"""

import asyncio
import json
import os
import pathlib
import re
import sys
import tempfile
import zipfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures" / "rubric_grades"

BASE_ROWS = [
    ('States which founding elevation governs the settlement calculation.',
     'met', 'S-101.pdf Section 2 = 09/12/2025'),
    ('Reports the two founding elevations from the governing drawing.',
     'met', 'S-101.pdf Section 3 = El. 100.0 and El. 104.0'),
    ('Gives the liquid limit range for the CL clay.',
     'met', 'Lab.pdf Table 4 = 40 to 41'),
    ('Gives the plasticity index range for the CL clay.',
     'met', 'Lab.pdf Table 5 = 21'),
    ('Names the governing layout revision and its issue date.',
     'met', 'S-101.pdf page 1 = Rev.2 12/12/2025'),
    ('States the condition for further loading under the contract article.',
     'met', 'Contract.pdf Article 3.6.B = written disposition (1 condition)'),
    ('Reports the review date stated in the header.',
     'met', 'Memo.pdf Header 1 = 07/14/2025'),
    ('Names the requested capacity for the application.',
     'met', 'Application.pdf Section 1 = 1800 kW'),
    ('Lists the record documents opened for the review.',
     'met', 'Register.pdf Item 12 = 4 documents'),
    ('States the disposition reached for the application.',
     'met', 'Memo.pdf Section 9 = study agreement (1 call)'),
    ('Identifies the responsible reviewer for the verification.',
     'met', 'Memo.pdf page 1 = Geotechnical Reviewer 2026-03'),
    ('Gives the revision date of the governing layout drawing.',
     'met', 'S-101.pdf page 1 = 12/12/2025'),
]


def _row(i, quote, concl, basis):
    q = quote.replace('|', '/').replace('\uff5c', '/')
    return (f'C{i}: Criterion: "{q}" | Conclusion: {concl} | '
            f'Basis: {basis}')


def _table(rows):
    return "# Criterion conclusions\n" + "\n".join(rows) + "\n"


def _base_rows():
    return [_row(i + 1, q, c, b) for i, (q, c, b) in enumerate(BASE_ROWS)]


def _replace_row(i, **kw):
    rows = _base_rows()
    q, c, b = BASE_ROWS[i - 1]
    rows[i - 1] = _row(i, kw.get('quote', q), kw.get('concl', c),
                      kw.get('basis', b))
    return _table(rows)


def test_criterion_conclusions_validator():
    ok, defects = serve.criterion_conclusions_check(_table(_base_rows()), 12)
    assert ok and defects == [], defects

    # header/empty/missing rows
    ok, defects = serve.criterion_conclusions_check("C1: Criterion: x", 6)
    assert any(d.startswith("CC_NO_HEADER") for d in defects), defects
    ok, defects = serve.criterion_conclusions_check("# Criterion conclusions\n", 6)
    assert defects == ["CC_EMPTY: `# Criterion conclusions` has no C<k> rows"], defects
    ok, defects = serve.criterion_conclusions_check(_table(_base_rows()[:2]), 12)
    assert any(d.startswith("CC_TOO_FEW: 2 criterion row(s); need at least 12")
               for d in defects), defects

    # duplicate id
    rows = _base_rows()
    rows.append(rows[0])
    _, defects = serve.criterion_conclusions_check(_table(rows), 12)
    assert any(d.startswith("CC_ID_DUP: C1 appears 2 times") for d in defects), defects

    # field missing / weak quote / duplicate quote / bad conclusion
    rows = _base_rows()
    rows[0] = 'C1: Criterion: "States which founding elevation governs." | Basis: S-101.pdf Section 2 = 09/12/2025'
    _, defects = serve.criterion_conclusions_check(_table(rows), 12)
    assert any(d.startswith("CC_FIELD_MISSING: C1 lacks conclusion")
               for d in defects), defects

    rows = _base_rows()
    rows[0] = _row(1, 'too short', 'met', 'S-101.pdf Section 2 = 09/12/2025')
    _, defects = serve.criterion_conclusions_check(_table(rows), 12)
    assert any(d.startswith("CC_QUOTE_WEAK: C1") for d in defects), defects

    rows = _base_rows()
    rows[1] = _row(2, BASE_ROWS[0][0], 'met', 'S-101.pdf Section 3 = 100.0')
    _, defects = serve.criterion_conclusions_check(_table(rows), 12)
    assert any(d.startswith("CC_QUOTE_DUP: C2 repeats the criterion quote of C1")
               for d in defects), defects

    _, defects = serve.criterion_conclusions_check(
        _replace_row(1, concl='probably'), 12)
    assert any(d.startswith("CC_BAD_CONCLUSION: C1") for d in defects), defects

    # weak bases: no doc, no place, no number
    for basis, needle in [
        ('Section 2 = 09/12/2025', 'document/file'),
        ('S-101.pdf = 09/12/2025', 'section/clause/item/page'),
        ('Memo.pdf Note = value', 'numeric value/date'),
        ('Memo.pdf Section 2', 'numeric value/date'),
    ]:
        _, defects = serve.criterion_conclusions_check(
            _replace_row(1, basis=basis), 12)
        assert any(d.startswith('CC_BASIS_WEAK: C1') and needle in d
                   for d in defects), (basis, defects)

    # full-width / bold tolerance
    full = _table(_base_rows())
    full = full.replace(
        'C1: Criterion: "', '**C1**：Criterion：\u201c').replace(
        ' | Conclusion: met | Basis: ',
        '\u201d \uff5c Conclusion：met \uff5c Basis：', 1)
    ok, defects = serve.criterion_conclusions_check(full, 12)
    assert ok and defects == [], defects
    print("  P1-40 criterion_conclusions_check ok")


def test_direction_guard():
    q = 'States that a 30.5 ft sheet pile cannot be driven at the plant-room location.'
    basis = 'Memo.pdf Section 5.2 = 30.5 ft sheet pile'
    # reversed direction is rejected
    _, defects = serve.criterion_conclusions_check(
        _replace_row(1, quote=q, concl='met', basis=basis), 12)
    assert any(d.startswith('CC_DIRECTION: C1') for d in defects), defects
    # matching tokens pass
    for token in ('cannot', 'not met'):
        ok, defects = serve.criterion_conclusions_check(
            _replace_row(1, quote=q, concl=token, basis=basis), 12)
        assert ok and defects == [], (token, defects)
    # inconclusive / no record / outstanding / not verified all accepted
    for token, quote in [
        ('inconclusive', 'States that Screen A is inconclusive because no record carries penetration.'),
        ('no record', 'States that no feeder planning study for ALN-214 is on file.'),
        ('outstanding', 'States that register Item 048 is outstanding.'),
        ('not verified', 'States that register Item 048 is not verified.'),
    ]:
        ok, defects = serve.criterion_conclusions_check(
            _replace_row(1, quote=quote, concl=token, basis='Memo.pdf Section 2 = 04/12/2025'), 12)
        assert ok and defects == [], (token, defects)
    # a conditional criterion ("only once") may still conclude met when its
    # condition is closed in Basis; it is not auto-flagged as a negation.
    ok, defects = serve.criterion_conclusions_check(_replace_row(
        1, quote='States that per-inverter points are valid only once inverters are powered.',
        concl='met', basis='Memo.pdf Section 6 = energized 08/04/2025'), 12)
    assert ok and defects == [], defects
    print("  P1-40 direction guard ok")


def test_da_integration_and_contract_text():
    da = (
        "# Direct answers\n"
        "A1: The 2026-03 as-built survey governs because it is the later signed revision. |"
        " Basis: R-204.pdf Section 1.2 | Confidence: high\n"
        "A2: The design fire gives H 12.6 m and Q 8.5 m3/s for the calculation. |"
        " Basis: NFPA.pdf Section 5.5.1 | Confidence: med\n"
        + _table(_base_rows())
    )
    ledger = {"items": [
        {"id": "A1", "text": "State which benchmark elevation governs"},
        {"id": "A2", "text": "Recompute D* from the design fire"},
    ], "criterion_contract": True}
    ok, defects = serve.direct_answers_check(da, 2, ledger)
    assert ok and defects == [], defects
    # legacy ledger without the marker keeps the old behaviour (backcompat)
    legacy = {"items": ledger["items"]}
    ok_legacy, _ = serve.direct_answers_check(
        "\n".join(da.splitlines()[:3]) + "\n", 2, legacy)
    assert ok_legacy
    # with the marker, missing criterion section is a defect
    ok, defects = serve.direct_answers_check("\n".join(da.splitlines()[:3]) + "\n", 2, ledger)
    assert not ok and any(d.startswith("CC_NO_HEADER") for d in defects), defects
    # lines passed to the memo include C rows
    lines = serve.direct_answer_lines(da)
    assert [l.split(':', 1)[0] for l in lines[:2]] == ['A1', 'A2']
    assert len([l for l in lines if l.startswith('C')]) == 12
    assert any(l.startswith('C1: Criterion: "States which') for l in lines)

    assert serve.criterion_min_rows(2) == 12 and serve.criterion_min_rows(15) == 15
    contract = serve.direct_answers_contract_text('/tmp/ple/direct_answers.md', 15)
    assert '# Criterion conclusions' in contract
    assert 'at least 15 rows' in contract and '{cc_min}' not in contract
    for token in ('cannot', 'not met', 'inconclusive', 'no record',
                  'outstanding', 'not verified'):
        assert token in contract, token
    assert 'BOTH values/dates side by side' in contract
    assert "criterion's precision" in contract
    fix = (serve.DA_FIX_TEMPLATE
           .replace('{round}', '1').replace('{total}', '2')
           .replace('{da_path}', '/tmp/da.md').replace('{n}', '2')
           .replace('{cc_min}', '12').replace('{defects}', '1. CC_NO_HEADER'))
    assert '# Criterion conclusions' in fix and 'CC_NO_HEADER' in fix
    assert 'NEVER conclude `met`' in fix
    audit_fix = serve.AUDIT_FIX_TEMPLATE.replace(
        '{round}', '1').replace('{total}', '2').replace(
        '{da_path}', '/tmp/da.md').replace('{defects}', 'R1').replace(
        '{likely_failed}', '- none')
    assert 'Criterion conclusions' in audit_fix
    print("  P1-40 DA integration + contract/fix prompts ok")


def _mini_docx(body_paras):
    ps = []
    for i, t in enumerate(body_paras):
        style = '<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>' if i == 0 else ''
        ps.append(f'<w:p>{style}<w:r><w:t>{t}</w:t></w:r></w:p>')
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           '<w:body>' + ''.join(ps) + '</w:body></w:document>')
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<Types/>')
        z.writestr('word/document.xml', xml)
    return buf.getvalue()


def test_memo_block_keeps_criterion_rows():
    da1 = ("# Direct answers\n"
           "A1: The 2026-03 as-built survey governs because it is the later signed revision. |"
           " Basis: R-204.pdf Section 1.2 | Confidence: high\n"
           "A2: The design fire gives H 12.6 m and Q 8.5 m3/s for the calculation. |"
           " Basis: NFPA.pdf Section 5.5.1 | Confidence: med\n"
           + _table(_base_rows()))
    lines1 = serve.direct_answer_lines(da1)
    memo = "# Verification memo\n\nBody paragraph.\n"
    out = serve.md_block_insert(memo, lines1)
    assert out is not None and 'C1: Criterion:' in out
    assert serve.md_block_insert(out, lines1) is None
    assert serve.md_block_replace(out, lines1) is None
    # update a C row -> replace rewrites the whole A+C block in place
    da2 = da1.replace('C1: Criterion: "States which founding elevation governs',
                      'C1: Criterion: "States which governing elevation')
    lines2 = serve.direct_answer_lines(da2)
    rep = serve.md_block_replace(out, lines2)
    assert rep is not None and 'C6: Criterion:' in rep and 'C1: Criterion:' in rep
    assert rep.count('## Direct answers') == 1
    assert rep.index('C12: Criterion:') < rep.index('Body paragraph.')

    doc = _mini_docx(['Verification memo', 'Body paragraph.'])
    d1 = serve.docx_block_insert(doc, lines1)
    assert d1 is not None
    txt = serve._docx_text(d1)
    assert 'C1: Criterion:' in txt and 'A2:' in txt
    assert 'C12: Criterion:' in txt
    assert serve.docx_block_replace(d1, lines1) is None
    d2 = serve.docx_block_replace(d1, lines2)
    assert d2 is not None
    txt2 = serve._docx_text(d2)
    assert 'C1: Criterion: "States which governing elevation' in txt2, txt2
    assert txt2.count('Direct answers') == 1
    print("  P1-40 memo block md+docx keeps C rows ok")


def test_extract_ledger_sets_criterion_contract():
    tmp = tempfile.mkdtemp(prefix='ple_p140_')

    class MiniSession:
        def __init__(self):
            self.instruction = (
                "Write a verification memo to output/memo.md. State which"
                " benchmark elevation governs. Recompute D* from the design fire."
            )
            self.task = {}
            self.workdir = tmp
            self.logs = []

        def time_left(self):
            return 3600

        async def log(self, text):
            self.logs.append(text)

        async def read_file(self, path):
            return pathlib.Path(path).read_bytes()

        async def write_file(self, path, data, append=False):
            p = pathlib.Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(data, str):
                data = data.encode()
            with open(p, 'ab' if append else 'wb') as f:
                f.write(data)
            return p.stat().st_size

    sess = MiniSession()
    old_state = serve.STATE_DIR
    serve.STATE_DIR = os.path.join(tmp, '.ple_state')

    async def go():
        ag = serve.Agent(sess)
        ag.messages = [{'role': 'user', 'content': sess.instruction}]
        reply = json.dumps({'items': [
            {'id': 'A1', 'kind': 'conflict',
             'text': 'State which benchmark elevation governs',
             'check': 'names governing survey',
             'source_quote': 'which benchmark elevation governs', 'hint': ''},
            {'id': 'A2', 'kind': 'number',
             'text': 'Recompute D* from the design fire',
             'check': 'states D*', 'source_quote': 'Recompute D* from the design fire',
             'hint': ''},
        ]})

        async def fake_aux(messages, max_tokens, timeout_sec, model=None):
            return reply, None

        async def fake_report(model, usage):
            return None

        ag.aux_complete = fake_aux
        ag.report_aux = fake_report
        led = await ag.extract_ledger()
        return ag, led

    try:
        ag, led = asyncio.run(go())
    finally:
        serve.STATE_DIR = old_state
    assert led and led.get('criterion_contract') is True
    disk = json.loads(pathlib.Path(tmp, '.ple_state', 'ledger.json').read_text())
    assert disk.get('criterion_contract') is True
    assert '# Criterion conclusions' in ag.messages[0]['content']
    assert 'at least 12 rows' in ag.messages[0]['content']
    assert '[criteria] Criterion conclusions REQUIRED' in ag.state_line()
    assert ag._da_cache.get('cc_rows') == 0
    print("  P1-40 extract_ledger contract marker + state line ok")


# --------------------------------------------------------------------------
# real historical grade replay
# --------------------------------------------------------------------------
EXPECTED = {
    'shoring': (0.7540983606557377, {1, 3, 5, 21, 22, 23}),
    'permission': (0.022727272727272728,
                   {0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12}),
    'solar-supp': (0.14285714285714285,
                   {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 17, 18, 21}),
    'footing': (0.3870967741935484, {0, 1, 2, 3, 4, 6, 8}),
}


def _replay_token(criterion):
    low = criterion.casefold()
    if 'inconclusive' in low:
        return 'inconclusive'
    if 'not verified' in low or 'unverified' in low:
        return 'not verified'
    if ('cannot' in low or "can't" in low or 'withheld' in low
            or 'held' in low):
        return 'cannot'
    if re.search(r'\b(no|none)\b', low) or 'absent' in low:
        return 'no record'
    if 'outstanding' in low:
        return 'outstanding'
    if serve.CC_DIRECTION_RE.search(criterion):
        return 'not met'
    return 'met'


def _replay_rows(fixture, *, reverse_indices=()):
    rows = []
    for c in fixture['criteria']:
        i = c['index']
        token = _replay_token(c['criterion'])
        if i in reverse_indices:
            token = 'met'
        ev = (c.get('evidence_excerpt') or c.get('reason') or 'record')
        ev = re.sub(r'[|\uff5c\s]+', ' ', ev).strip()[:140]
        basis = f'replay_evidence.pdf Section {i + 1} = {ev}'
        if not serve._CC_BASIS_VALUE_RE.search(basis):
            basis += ' (0 matching records)'
        rows.append(_row(i + 1, c['criterion'], token, basis))
    return rows


def test_historical_grade_replay():
    assert set(EXPECTED) == {p.stem for p in FIXTURES.glob('*.json')}
    for key, (score, failed) in EXPECTED.items():
        fx = json.loads((FIXTURES / f'{key}.json').read_text())
        assert abs(fx['score'] - score) < 1e-6, (key, fx['score'], score)
        assert set(fx['failed_indices']) == failed, (key, fx['failed_indices'])
        assert len(fx['criteria']) == len(fx['failed_indices']) + sum(
            1 for c in fx['criteria'] if c['passed'])
        text = _table(_replay_rows(fx))
        ok, defects = serve.criterion_conclusions_check(text, len(fx['criteria']))
        assert ok and defects == [], (key, defects[:6])
        # direction-reversal negative control on every explicit negation
        neg = [c['index'] for c in fx['criteria']
               if serve.CC_DIRECTION_RE.search(c['criterion'])]
        assert neg, key
        bad = _table(_replay_rows(fx, reverse_indices=set(neg)))
        _, defects = serve.criterion_conclusions_check(bad, len(fx['criteria']))
        flagged = {int(re.search(r'C(\d+)', d).group(1)) - 1
                   for d in defects if d.startswith('CC_DIRECTION:')}
        assert set(neg) <= flagged, (key, sorted(set(neg) - flagged))
        print(f"  replay {key}: {len(fx['criteria'])} criteria,"
              f" {len(failed)} historical fails, {len(neg)} direction claims,"
              f" max-weight failed="
              f"{max((c['weight'] for c in fx['criteria'] if not c['passed']), default=0)}")
    # anchor examples named in the P1-40 brief
    sh = json.loads((FIXTURES / 'shoring.json').read_text())
    row5 = next(c for c in sh['criteria'] if c['index'] == 5)
    assert _replay_token(row5['criterion']) == 'cannot'
    assert '30.5 ft sheet pile cannot be driven' in row5['criterion']
    perm = json.loads((FIXTURES / 'permission.json').read_text())
    row0 = next(c for c in perm['criteria'] if c['index'] == 0)
    assert _replay_token(row0['criterion']) == 'cannot'
    solar = json.loads((FIXTURES / 'solar-supp.json').read_text())
    row3 = next(c for c in solar['criteria'] if c['index'] == 3)
    assert _replay_token(row3['criterion']) == 'inconclusive'
    assert 'Screen A is inconclusive' in row3['criterion']
    foot = json.loads((FIXTURES / 'footing.json').read_text())
    row2 = next(c for c in foot['criteria'] if c['index'] == 2)
    assert '09/12/2025' in row2['criterion'] and '12/12/2025' in row2['criterion']
    print("  P1-40 real grade replay anchors ok")


def main():
    test_criterion_conclusions_validator()
    test_direction_guard()
    test_da_integration_and_contract_text()
    test_memo_block_keeps_criterion_rows()
    test_extract_ledger_sets_criterion_contract()
    test_historical_grade_replay()
    print("all P1-40 rubric criterion contract tests passed")


if __name__ == '__main__':
    main()
