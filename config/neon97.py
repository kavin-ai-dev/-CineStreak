"""Parse the Neon PostgreSQL URL without printing credentials."""
from urllib.parse import urlsplit, unquote, parse_qs


def database_config(url):
    try:
        u = urlsplit(url)
        host = u.hostname
        port = u.port or 5432
        user, password = unquote(u.username or ''), unquote(u.password or '')
        name = unquote(u.path.removeprefix('/'))
        query = parse_qs(u.query, keep_blank_values=True)
        if (u.scheme not in ('postgresql','postgres') or not host or not host.endswith('.neon.tech')
                or not user or not password or not name or '/' in name or u.fragment or not 1 <= port <= 65535
                or set(query) - {'sslmode','channel_binding'}
                or any(len(v) != 1 for v in query.values())
                or query.get('sslmode',['require'])[0] not in ('require','verify-ca','verify-full')
                or query.get('channel_binding',['require'])[0] not in ('require','prefer')):
            raise ValueError
    except (TypeError, ValueError, AttributeError):
        raise ValueError('Provide a valid TLS-enabled Neon PostgreSQL connection URL.') from None
    return {'ENGINE':'django.db.backends.postgresql','NAME':name,'USER':user,'PASSWORD':password,
            'HOST':host,'PORT':port,'CONN_MAX_AGE':0,'DISABLE_SERVER_SIDE_CURSORS':True,
            'OPTIONS':{'sslmode':'verify-full','channel_binding':'require','connect_timeout':15}}
