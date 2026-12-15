"""Local development configuration and bounded public catalog disk cache."""
import json, os, re, sqlite3, sys, time
from pathlib import Path

def location():
    return Path(os.environ.get('CINESTREAK_LOCAL_DIR') or Path.home()/'.cinestreak')

def read_local_token():
    # Tests must not read real developer credentials.
    from django.conf import settings
    if 'test' in sys.argv or (settings.configured and getattr(settings,'CINESTREAK_ENV_TOKEN_ONLY',False)): return ''
    try: return (location()/'tmdb-token.txt').read_text(encoding='utf-8-sig').strip()
    except (OSError, UnicodeError): return ''

def read_token():
    return os.environ.get('TMDB_READ_TOKEN','').strip() or read_local_token()

def enabled(path):
    # No searches, accounts, personalized selections, credentials or request headers on disk.
    return 'test' not in sys.argv and bool(re.fullmatch(r'(?:discover/(?:movie|tv)|trending/(?:all|movie|tv)/(?:day|week)|(?:movie|tv|person)/[0-9]+(?:/season/[0-9]+)?|(?:movie|tv)/[0-9]+/recommendations)',path))

def connect():
    root=location(); root.mkdir(mode=0o700,parents=True,exist_ok=True)
    conn=sqlite3.connect(root/'public-cache-v55.sqlite3',timeout=0.2)
    conn.execute('CREATE TABLE IF NOT EXISTS catalog (key TEXT PRIMARY KEY, saved REAL, body TEXT)')
    return conn

def read(key,path):
    if not enabled(path): return None,None
    try:
        from contextlib import closing
        with closing(connect()) as conn:
            row=conn.execute('SELECT saved,body FROM catalog WHERE key=?',(key,)).fetchone()
        if row and 0<=time.time()-row[0]<=86400:
            data=json.loads(row[1]); return (data if time.time()-row[0]<900 else None),data
    except (OSError,sqlite3.Error,ValueError): pass
    return None,None

def save(key,path,data):
    if not enabled(path): return
    try:
        body=json.dumps(data,ensure_ascii=False,separators=(',',':'))
        if len(body.encode())>1_000_000: return
        from contextlib import closing
        with closing(connect()) as conn, conn:
            conn.execute('DELETE FROM catalog WHERE saved<?',(time.time()-86400,))
            conn.execute('INSERT OR REPLACE INTO catalog VALUES (?,?,?)',(key,time.time(),body))
            conn.execute('DELETE FROM catalog WHERE key IN (SELECT key FROM catalog ORDER BY saved DESC LIMIT -1 OFFSET 120)')
    except (OSError,sqlite3.Error,ValueError): pass
