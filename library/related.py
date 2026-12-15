"""Cross-format genre matching; separate request, no critical-path API work."""
from . import tmdb
import math
import re
from collections import Counter

_STOP = set("a an the and or but for of in on at to from with by as is are was were be been being it its he she they them his her their who when where what which that this these those after before into about out over under up down can will must has have had becomes become find finds new life lives world story young man woman people one two years year time set takes take".split())

def plot_terms(text):
    if not isinstance(text, str): return Counter()
    return Counter(w for w in re.findall(r"[^\W\d_]+", text.casefold()[:5000]) if len(w) >= 4 and w not in _STOP)

def plot_similarity(source, candidate):
    other = plot_terms(candidate)
    if not source or not other: return 0.0
    dot = sum(n * other.get(w, 0) for w, n in source.items())
    return dot / math.sqrt(sum(n*n for n in source.values()) * sum(n*n for n in other.values()))

MOVIE={'action':28,'adventure':12,'animation':16,'comedy':35,'crime':80,'documentary':99,'drama':18,'family':10751,'fantasy':14,'history':36,'horror':27,'music':10402,'mystery':9648,'romance':10749,'science fiction':878,'thriller':53,'war':10752,'western':37}
TV={'action & adventure':10759,'animation':16,'comedy':35,'crime':80,'documentary':99,'drama':18,'family':10751,'kids':10762,'mystery':9648,'news':10763,'reality':10764,'sci-fi & fantasy':10765,'soap':10766,'talk':10767,'war & politics':10768,'western':37}
TO_MOVIE={'action & adventure':['action','adventure'],'sci-fi & fantasy':['science fiction','fantasy'],'war & politics':['war','history'],'kids':['family']}
TO_TV={'action':['action & adventure'],'adventure':['action & adventure'],'science fiction':['sci-fi & fantasy'],'fantasy':['sci-fi & fantasy'],'war':['war & politics'],'history':['war & politics'],'thriller':['mystery','crime'],'horror':['mystery','sci-fi & fantasy'],'romance':['drama']}

def target_genres(names,target):
    mapping=TO_MOVIE if target=='movie' else TO_TV
    codes=MOVIE if target=='movie' else TV
    result=[]
    for name in names:
        if not isinstance(name,str): continue
        key=name.casefold()
        for candidate in mapping.get(key,[key]):
            if candidate in codes and codes[candidate] not in result: result.append(codes[candidate])
    return result



def source_genres(source_kind, title):
    names = [g for g in (title.get('genres') or []) if isinstance(g, str)]
    if names:
        return names
    codes = MOVIE if source_kind == 'movie' else TV
    ids = title.get('genre_ids') or []
    return [name for name, code in codes.items() if code in ids]


def _rank(data, source_kind, tmdb_id, target, genres, overview="", native=False):
    from django.core.cache import cache
    source_terms = plot_terms(overview)
    def popularity(row):
        try:
            value = float(row.get('popularity') or 0)
            return value if math.isfinite(value) else 0
        except (ValueError, TypeError, OverflowError):
            return 0
    def overlap(row):
        ids = row.get('genre_ids')
        return len(set(genres).intersection(g for g in ids if isinstance(g, int))) if isinstance(ids, list) else 0
    rows = data.get('results')
    if not isinstance(rows, list):
        raise tmdb.TMDBError('The movie service returned an incomplete recommendation response.', status=503)
    rows = [r for r in rows if isinstance(r, dict) and type(r.get('id')) is int
            and 0 < r['id'] <= 2147483647 and not r.get('adult')
            and not (source_kind == target and r['id'] == tmdb_id) and overlap(r)
            and isinstance(r.get('title' if target == 'movie' else 'name'), str)]
    if source_terms:
        def relevance(row):
            ids = {g for g in row.get('genre_ids', []) if type(g) is int}
            shared = ids.intersection(genres)
            # Genre relevance and plot vocabulary matter more than popularity.
            # Generic drama/family matches receive less weight than specific genres.
            weights = lambda g: .35 if g in (18, 10751) else 1.0
            coverage = sum(weights(g) for g in shared) / max(.01, sum(weights(g) for g in genres))
            precision = sum(weights(g) for g in shared) / max(.01, sum(weights(g) for g in ids))
            plot = plot_similarity(source_terms, row.get('overview'))
            return .40 * coverage + .15 * precision + .45 * plot
        # Preserve the title-specific upstream ordering as a tie-breaker.
        native_order = {r['id']: i for i, r in enumerate(rows)}
        rows.sort(key=lambda r: (-relevance(r), native_order[r['id']] if native else -popularity(r), r['id']))
    else:
        rows.sort(key=lambda r: (-overlap(r), -popularity(r), r['id']))
    result, seen = [], set()
    for raw in rows:
        if raw['id'] in seen:
            continue
        seen.add(raw['id'])
        item = tmdb.normalize(raw, target)
        key = f"tmdb-preview:{target}:{item['tmdb_id']}"
        if cache.get(key) is None:
            cache.set(key, item, 86400)
        result.append(item)
        if len(result) == 12:
            break
    return result


def single_genre(genres):
    # Avoid broad drama/family when a more specific mapped genre is available.
    return next((g for g in genres if g not in (18, 10751)), genres[0])


def recommendations(source_kind, tmdb_id, target, saved_genres=None):
    title = tmdb.preview(source_kind, tmdb_id) or {}
    names = source_genres(source_kind, title) or (saved_genres or [])
    if not names:
        title = tmdb.details(source_kind, tmdb_id)
        names = source_genres(source_kind, title)
    genres = target_genres(names, target)
    if not genres:
        return []
    overview = title.get('overview') or ''
    has_plot = bool(plot_terms(overview))
    # Use TMDB's title-specific recommendations when source plot metadata is available.
    # Existing genre discovery remains the fallback, including when a native list is empty.
    if has_plot and source_kind == target:
        try:
            rows = _rank(tmdb.fetch(f'{source_kind}/{tmdb_id}/recommendations', language='en-US', page=1), source_kind, tmdb_id, target, genres, overview, native=True)
            if rows:
                return rows
        except tmdb.TMDBError as exc:
            if exc.status not in (400, 403, 404, 503):
                raise
    params = dict(sort_by='popularity.desc', include_adult='false', language='en-US', page=1)
    queries = ['|'.join(map(str, genres))]
    if len(genres) > 1:
        queries.append(str(single_genre(genres)))
    # When each of two or more source genres maps to one distinct target genre,
    # prefer a narrower intersection before the existing broader fallback.
    if has_plot:
        anchors = []
        for name in names:
            mapped = target_genres([name], target)
            if len(mapped) == 1 and mapped[0] not in (18, 10751) and mapped[0] not in anchors:
                anchors.append(mapped[0])
        if len(anchors) >= 2:
            queries.insert(0, ','.join(map(str, anchors[:2])))
    first_error = None
    had_response = False
    for query in queries:
        try:
            result = _rank(tmdb.fetch('discover/'+target, with_genres=query, **params), source_kind, tmdb_id, target, genres, overview)
            had_response = True
            if result:
                return result
        except tmdb.TMDBError as exc:
            # Never multiply authentication or rate-limit failures. For a rejected
            # compound filter or interrupted connection, try a simpler request once.
            if exc.status in (401, 429, 404) or exc.status not in (400, 403, 503):
                raise
            if first_error is None:
                first_error = exc
    if had_response:
        return []
    if first_error:
        raise first_error
    return []
