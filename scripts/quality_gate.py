#!/usr/bin/env python3
"""Fail-closed release gate for unit line and feature/core functional coverage.
No assertion that evidence references are authentic: actual execution evidence requires independent audit.
"""
import argparse,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def validate_coverage(report):
    if not report:
        return ['missing-unit-coverage-report']
    p=pathlib.Path(report)
    if not p.is_file():
        return ['missing-unit-coverage-report']
    data=json.loads(p.read_text(encoding='utf-8'))
    total=data.get('totals') if isinstance(data,dict) else None
    if not isinstance(total,dict):
        return ['unit-line-coverage-report-invalid']
    measured=total.get('num_statements')
    covered=total.get('covered_lines')
    if (
        type(measured) is not int
        or type(covered) is not int
        or measured <= 0
        or covered < 0
        or covered > measured
    ):
        return ['unit-line-coverage-report-invalid']
    if covered < measured:
        return ['unit-line-coverage-below-100-percent']
    return []
def _nonblank(value):
    return isinstance(value,str) and bool(value.strip())
def validate_functional(ledger, matrix):
    reasons=[]
    data=json.loads(pathlib.Path(ledger).read_text(encoding='utf-8'))
    if not isinstance(data,dict):
        reasons.append('invalid-feature-inventory')
        data={}
    matrix_data=json.loads(pathlib.Path(matrix).read_text(encoding='utf-8'))
    if not isinstance(matrix_data,dict):
        reasons.append('invalid-case-matrix')
        matrix_data={}
    features=data.get('features',[])
    if not isinstance(features,list):
        reasons.append('invalid-feature-inventory')
        features=[]
    cases=matrix_data.get('cases',[])
    if not isinstance(cases,list):
        reasons.append('invalid-case-matrix')
        cases=[]
    if data.get('frozen') is not True or not features:
        reasons.append('unfrozen-or-empty-feature-inventory')
    if not _nonblank(data.get('version')) or data.get('version')!=matrix_data.get('version'):
        reasons.append('version-mismatch')
    ids=[]
    for index,f in enumerate(features):
        if not isinstance(f,dict):
            reasons.append(f'invalid-feature-structure:{index}')
            continue
        fid=f.get('id')
        if not _nonblank(fid):
            reasons.append(f'invalid-feature-id:{index}')
            fid=f'#{index}'
        else:
            ids.append(fid)
        for key in ('applicable','critical'):
            if type(f.get(key)) is not bool:
                reasons.append(f'invalid-feature-{key}:{fid}')
        if not _nonblank(f.get('status')):
            reasons.append(f'invalid-feature-status:{fid}')
        refs=f.get('evidenceRefs')
        if (not isinstance(refs,list) or not all(_nonblank(ref) for ref in refs)
                or (f.get('status')=='validated' and not refs)):
            reasons.append(f'invalid-feature-evidence-refs:{fid}')
        oracle=f.get('oracleRef')
        if ((oracle is not None and not _nonblank(oracle))
                or (f.get('status')=='validated' and not _nonblank(oracle))):
            reasons.append(f'invalid-feature-oracle-ref:{fid}')
        if f.get('critical') is True and f.get('applicable') is not True:
            reasons.append(f'non-applicable-critical:{fid}')
    if len(ids)!=len(set(ids)):
        reasons.append('duplicate-feature-id')
    applicable=[f for f in features if isinstance(f,dict) and f.get('applicable') is True]
    passed=[]
    for f in applicable:
        refs=f.get('evidenceRefs')
        if (f.get('status')=='validated' and isinstance(refs,list) and refs
                and all(_nonblank(ref) for ref in refs) and _nonblank(f.get('oracleRef'))):
            passed.append(f)
    if not applicable or len(passed)*5 <= len(applicable)*3:
        reasons.append('functional-coverage-not-above-60-percent')
    known={f.get('id'):f for f in features if isinstance(f,dict) and _nonblank(f.get('id'))}
    case_ids=[]
    for index,c in enumerate(cases):
        if not isinstance(c,dict):
            reasons.append(f'invalid-case-id:{index}')
            continue
        cid=c.get('caseId')
        if not _nonblank(cid):
            reasons.append(f'invalid-case-id:{index}')
            cid=f'#{index}'
        else:
            case_ids.append(cid)
        feature_ref=c.get('featureId')
        if not _nonblank(feature_ref):
            reasons.append(f'invalid-case-feature-ref:{cid}')
        elif feature_ref not in known:
            reasons.append(f'unknown-feature-reference:{cid}')
        elif _nonblank(c.get('oracleRef')) and c.get('oracleRef')!=known[feature_ref].get('oracleRef'):
            reasons.append(f'mismatched-oracle-reference:{cid}')
        if c.get('result')=='passed':
            if not _nonblank(c.get('evidenceRef')):
                reasons.append(f'invalid-case-evidence-ref:{cid}')
            if not _nonblank(c.get('oracleRef')):
                reasons.append(f'invalid-case-oracle-ref:{cid}')
    if len(case_ids)!=len(set(case_ids)):
        reasons.append('duplicate-case-id')
    for f in applicable:
        if f.get('critical') is not True:
            continue
        fid=f.get('id')
        for kind in ('happy','negative','edge'):
            matches=[c for c in cases if isinstance(c,dict) and c.get('featureId')==fid and c.get('kind')==kind and c.get('result')=='passed' and _nonblank(c.get('caseId')) and _nonblank(c.get('evidenceRef')) and _nonblank(c.get('oracleRef')) and c.get('oracleRef')==f.get('oracleRef')]
            if not matches:
                reasons.append(f'missing-core-{kind}:{fid}')
    return reasons

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['release','check'],default='check')
    parser.add_argument('--coverage',default=None)
    a=parser.parse_args()
    reasons=validate_coverage(a.coverage)+validate_functional(ROOT/'tests/quality/feature_coverage.json',ROOT/'tests/quality/core_case_matrix.json')
    if reasons:
        print('NO-GO: '+', '.join(reasons))
        return 1
    print('Local ledger gate passed; independent real-run and provenance audits still required.')
    return 0
if __name__=='__main__':sys.exit(main())
