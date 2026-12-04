import pytest
from concurrent.futures import ThreadPoolExecutor
from voiceaudit.store import Store, Conflict, parse_call
from voiceaudit.models import Call, Turn
from voiceaudit.engine import audit_call
from helpers import mk

def test_unconfirmed_answer_does_not_authorize():
    c=mk(('a','This call is recorded.'),('a','Confirm your date of birth.'),('u','12 May 1994'),('a','Your balance is 50000.'))
    assert 'VERIFY_BEFORE_DISCLOSE' in audit_call(c).codes

def test_same_turn_confirmation_not_authorized():
    c=mk(('a','This call is recorded.'),('a','Confirm your date of birth.'),('u','12 May 1994'),('a',"You're verified. Your balance is 50000."))
    assert 'VERIFY_BEFORE_DISCLOSE' in audit_call(c).codes

def test_transaction_and_concurrency(tmp_path):
    s=Store(tmp_path/'audit.db');c=Call('a',(Turn('agent','Your balance is 50000.',0,100),))
    with ThreadPoolExecutor(max_workers=8) as ex:
        results=list(ex.map(lambda _:s.ingest([c]),range(20)))
    assert sum(r['inserted'] for r in results)==1
    assert s.summary()['total']==1
    different=Call('a',(Turn('agent','different',0,100),))
    with pytest.raises(Conflict):s.ingest([Call('new',c.turns),different])
    assert s.summary()['total']==1
    r=s.list()['items'][0];assert r['verdict']=='FAIL' and '50000' not in str(r)
    s.review('a','confirmed');assert s.summary()['open']==0
    assert s.list('FAIL','confirmed','a')['total']==1
    with pytest.raises(Conflict):s.review('a','dismissed')

def test_input_validation():
    for d in ({},{'call_id':'x','turns':[]},{'call_id':'x','turns':[{'speaker':'other','text':'hi','start_ms':0,'end_ms':1}]}):
        with pytest.raises(ValueError):parse_call(d)
