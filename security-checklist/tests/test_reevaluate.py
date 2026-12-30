import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluator'))
from reevaluate import plan


class Reassessment(unittest.TestCase):
    def setUp(self):
        self.now = '2027-01-01T00:00:00+00:00'
        self.valid = {'target_sha':'a'*40,'catalog_sha256':'b'*64,'items':[
            {'id':'SEC-001.1','fingerprint':'x','evidence_sha256':'c'*64,
             'expires_at':'2027-01-01T01:00:00+00:00','result':'양호','evidence':'E1'}]}

    def test_reuse_only_proven_unexpired(self):
        self.assertEqual(plan(self.valid,self.valid,self.now)['reuse'], ['SEC-001.1'])

    def test_expiry_boundary_forces_all(self):
        changed=json.loads(json.dumps(self.valid))
        changed['items'][0]['expires_at']=self.now
        p=plan(self.valid,changed,self.now)
        self.assertEqual(p['reevaluate'],['SEC-001.1'])
        self.assertTrue(p['whole_scope'])

    def test_changed_evidence_and_new_missing_ids(self):
        for change in ('evidence','new','missing'):
            with self.subTest(change=change):
                old=json.loads(json.dumps(self.valid));cur=json.loads(json.dumps(self.valid))
                if change=='evidence':cur['items'][0]['evidence_sha256']='d'*64
                if change=='new':cur['items'].append({**cur['items'][0],'id':'SEC-001.2'})
                if change=='missing':old['items'].append({**old['items'][0],'id':'SEC-001.2'})
                self.assertTrue(plan(old,cur,self.now)['whole_scope'])

    def test_unknown_impact_or_unverified_forces_all(self):
        for field,value in [('target_sha',''),('catalog_sha256',''),('evidence_sha256',''),('result','미확인'),('evidence','')]:
            with self.subTest(field=field):
                cur=json.loads(json.dumps(self.valid))
                if field in cur: cur[field]=value
                else:cur['items'][0][field]=value
                self.assertTrue(plan(self.valid,cur,self.now)['whole_scope'])

    def test_reject_duplicates(self):
        cur=json.loads(json.dumps(self.valid));cur['items'].append(cur['items'][0])
        with self.assertRaises(ValueError):plan(self.valid,cur,self.now)
