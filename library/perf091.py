"""Bounded parallelism for public catalog reads and coarse server timing."""
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from threading import BoundedSemaphore
from time import perf_counter

# One additional worker across this process. The TMDB client retains its own
# three-request upstream limit. No unbounded work queue and no user DB work.
_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='cs-catalog')
_lease = BoundedSemaphore(1)

def public_pair(first, second):
    """Return two public reads in input order; fall back to serial under load."""
    if not _lease.acquire(blocking=False):
        return first(), second()
    try:
        future = _worker.submit(first)
    except Exception:
        _lease.release()
        raise
    try:
        result = second()
        return future.result(), result
    finally:
        # Wait before releasing the lease even when the caller's read failed.
        try:
            future.result()
        except Exception:
            pass
        finally:
            _lease.release()

def timed(view):
    """Expose aggregate view duration only; no URLs, queries, credentials or user IDs."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        start = perf_counter()
        response = view(request, *args, **kwargs)
        duration = max(0, (perf_counter() - start) * 1000)
        metric = f'cs_view;dur={duration:.1f}'
        previous = response.get('Server-Timing', '')
        response['Server-Timing'] = f'{previous}, {metric}' if previous else metric
        return response
    return wrapped
