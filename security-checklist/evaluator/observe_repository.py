#!/usr/bin/env python3
"""Offline submission-completeness observation for a fixed Git source revision.
No live probes or attacks. Absence from an explicitly empty submission set is
not a claim that a system lacks a control. It blocks the withdrawal gate.
Detailed per-ID results stay in the caller's private output directory.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
from withdrawal_gate import evaluate


def run(repo, revision, output):
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    sha=subprocess.check_output(['git','rev-parse',revision+'^{commit}'],cwd=repo,text=True,env=env).strip()
    p='security-checklist/checklist/headless-software-security-checklist.csv'
    content=subprocess.check_output(['git','show',sha+':'+p],cwd=repo,env=env)
    rows=list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'))))
    required=[r for r in rows if r['철수 전 필수 확인'].strip()=='필수' or (r.get('차단선') or '').strip()]
    target=Path(output);target.mkdir(parents=True,exist_ok=True)
    if any(target.iterdir()):raise ValueError('use an empty private output directory')
    results=[{'id':r['ID'],'result':'미확인',
              'evidence':'No item-specific submission supplied to this offline evaluator. Source requirement: https://github.com/ContextualWisdomLab/kisa-csap-security/blob/'+sha+'/'+p,
              'action':'Request and independently inspect: '+r['제출 증적'],
              'requirement':r['점검 요구사항'],'source_sha':sha} for r in required]
    (target/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    os.chmod(target/'results.json', 0o600)
    report=evaluate(rows,results)
    report.update({'target_sha':sha,'catalog_sha256':hashlib.sha256(content).hexdigest(),
                   'executed_at':dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
                   'mode':'offline-submission-completeness','submitted_evidence_objects':0,
                   'total_catalog':len(rows),'na_approved':0,'live_observation_performed':False,
                   'note':'No item-specific submission supplied; not proof of control absence or adverse runtime behavior.'})
    (target/'gate.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    public={k:v for k,v in report.items() if k!='failures'}
    print(json.dumps(public,ensure_ascii=False,indent=2))
    return 1 if report['gate']=='FAIL' else 0


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',default='.');parser.add_argument('--revision',required=True);parser.add_argument('--private-output',required=True)
    a=parser.parse_args()
    raise SystemExit(run(a.repo,a.revision,a.private_output))
