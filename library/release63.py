"""Date-only TMDB metadata: no inferred dates or timezone conversion of release days."""
from datetime import date, datetime
from zoneinfo import ZoneInfo


def today():
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


def parse_date(value):
    if not isinstance(value,str) or len(value)!=10:
        return None
    try:
        parsed=date.fromisoformat(value)
        return parsed if parsed.isoformat()==value else None
    except ValueError:
        return None


def display(value):
    day=parse_date(value)
    return day.strftime('%d %b %Y') if day else ''


def date_fields(value,kind,day=None):
    day=day or today()
    parsed=parse_date(value)
    return {'release_date':parsed.isoformat() if parsed else '',
            'release_display':display(value),
            'release_label':('Series premiere' if kind=='tv' else 'Primary release date'),
            'upcoming':bool(parsed and parsed>day)}


def regional_theatrical(data,country='IN'):
    # A timestamp in TMDB release-date metadata represents a listed calendar day.
    # Do not shift midnight into a different day by applying a timezone conversion.
    dates={2:set(),3:set()}
    for region in (data.get('release_dates') or {}).get('results',[]):
        if not isinstance(region,dict) or region.get('iso_3166_1')!=country: continue
        for row in region.get('release_dates') or []:
            if not isinstance(row,dict): continue
            kind=row.get('type'); value=row.get('release_date')
            day=parse_date(value[:10]) if isinstance(value,str) else None
            if kind in dates and day: dates[kind].add(day)
    return [{'label':label,'date':min(dates[kind]).strftime('%d %b %Y')}
            for kind,label in ((3,'India theatrical release'),(2,'India limited theatrical release')) if dates[kind]]


def next_episode(data):
    row=data.get('next_episode_to_air') or {}
    if not isinstance(row,dict): return None
    day=display(row.get('air_date'))
    if not day: return None
    season,episode=row.get('season_number'),row.get('episode_number')
    label=f'Season {season}, episode {episode}' if type(season) is int and type(episode) is int else 'Next listed episode'
    return {'label':label,'date':day}
