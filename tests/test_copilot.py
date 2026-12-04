import json
from unittest.mock import patch, MagicMock
import pytest
from voiceaudit.copilot import answer, Unavailable, _last
from voiceaudit.store import Store

def test_missing_key(tmp_path, monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY',raising=False)
    with pytest.raises(Unavailable): answer(Store(tmp_path/'a.db'),'Explain risks')

def test_read_only_groq(tmp_path, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-secret')
    _last.clear()
    store=Store(tmp_path/'a.db')
    response=MagicMock(); response.__enter__.return_value.read.return_value=json.dumps({'choices':[{'message':{'content':'No audits yet.'}}]}).encode()
    with patch('voiceaudit.copilot.urlopen',return_value=response) as send:
        assert answer(store,'Explain risks')['answer']=='No audits yet.'
        request=send.call_args.args[0]
        assert request.full_url.startswith('https://api.groq.com/')
        assert 'test-secret' not in request.data.decode()
    assert store.summary()['total']==0
