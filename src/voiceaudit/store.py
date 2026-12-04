"""Transactional, idempotent audit ledger. Never persists raw transcript text."""
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from .engine import audit_call
from .io import call_to_dict
from .models import Call, Turn

POLICY = '2.0'

def now():
    return datetime.now(timezone.utc).isoformat()

def parse_call(d):
    if not isinstance(d, dict) or not isinstance(d.get('call_id'), str) or not 1 <= len(d['call_id']) <= 128:
        raise ValueError('call_id must be a string of 1–128 characters')
    turns = d.get('turns')
    if not isinstance(turns, list) or not 1 <= len(turns) <= 500:
        raise ValueError('Expected 1–500 turns')
    result = []
    for t in turns:
        if not isinstance(t, dict) or t.get('speaker') not in ('agent','user') or not isinstance(t.get('text'), str) or len(t['text']) > 4000:
            raise ValueError('Invalid speaker or text (maximum 4000 characters)')
        if any(type(t.get(k)) is not int or not 0 <= t[k] <= 86400000 for k in ('start_ms','end_ms')):
            raise ValueError('Invalid timestamp type or range')
        result.append(Turn(t['speaker'], t['text'], t['start_ms'], t['end_ms']))
    return Call(d['call_id'], tuple(result))

class Conflict(ValueError): pass

class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.db() as c:
            c.execute('PRAGMA journal_mode=WAL')
            c.executescript('''CREATE TABLE IF NOT EXISTS audits(id TEXT PRIMARY KEY, digest TEXT NOT NULL, verdict TEXT NOT NULL, risk INTEGER NOT NULL, violations TEXT NOT NULL, turns INTEGER NOT NULL, created TEXT NOT NULL, policy TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reviews(seq INTEGER PRIMARY KEY, id TEXT NOT NULL REFERENCES audits(id), decision TEXT NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS audit_verdict ON audits(verdict, status);''')
    @contextmanager
    def db(self):
        c = sqlite3.connect(self.path, timeout=15)
        c.row_factory = sqlite3.Row
        try:
            with c: yield c
        finally: c.close()
    def ingest(self, calls, source='uploaded'):
        rows=[]
        for call in calls:
            digest=hashlib.sha256(json.dumps(call_to_dict(call),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            v=audit_call(call)
            # Keep witnesses, not transcript excerpts containing financial identifiers.
            violations=[{'code':x.code,'severity':x.severity,'turn':x.turn_index} for x in v.violations]
            rows.append((call.call_id,digest,v.verdict,v.risk,json.dumps(violations),len(call.turns),now(),POLICY,source,'closed' if v.verdict=='PASS' else 'open'))
        inserted=0
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            for row in rows:
                old=c.execute('SELECT digest FROM audits WHERE id=?',(row[0],)).fetchone()
                if old:
                    if old['digest'] != row[1]: raise Conflict('Call ID already exists with different content')
                    continue
                c.execute('INSERT INTO audits VALUES(?,?,?,?,?,?,?,?,?,?)',row); inserted+=1
        return {'inserted':inserted,'duplicates':len(rows)-inserted}
    def list(self, verdict='', status='', q='', limit=50, offset=0):
        with self.db() as c:
            where="WHERE (? = '' OR verdict=?) AND (? = '' OR status=?) AND (? = '' OR instr(id,?)>0)"
            args=(verdict,verdict,status,status,q,q)
            total=c.execute('SELECT count(*) FROM audits '+where,args).fetchone()[0]
            rows=c.execute('SELECT id,verdict,risk,violations,turns,created,policy,source,status FROM audits '+where+' ORDER BY created DESC,id LIMIT ? OFFSET ?',(*args,limit,offset)).fetchall()
        return {'total':total,'items':[dict(r,violations=json.loads(r['violations'])) for r in rows]}
    def summary(self):
        with self.db() as c:
            counts={r[0]:r[1] for r in c.execute('SELECT verdict,count(*) FROM audits GROUP BY verdict')}
            open_count=c.execute("SELECT count(*) FROM audits WHERE status='open'").fetchone()[0]
            codes={r[0]:r[1] for r in c.execute("SELECT json_extract(j.value,'$.code'),count(*) FROM audits,json_each(violations) j GROUP BY 1 ORDER BY 2 DESC")}
            sources={r[0]:r[1] for r in c.execute('SELECT source,count(*) FROM audits GROUP BY source')}
        return {'counts':counts,'total':sum(counts.values()),'open':open_count,'codes':codes,'sources':sources}
    def review(self,id,decision):
        if decision not in ('confirmed','dismissed','escalated'): raise ValueError('Invalid decision')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            changed=c.execute("UPDATE audits SET status=? WHERE id=? AND status='open'",(decision,id)).rowcount
            if not changed: raise Conflict('Call not open or not found')
            c.execute('INSERT INTO reviews(id,decision,created) VALUES(?,?,?)',(id,decision,now()))
