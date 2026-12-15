"""Personal activity calendar, derived from saved viewing records, not demo data."""
from collections import Counter
from datetime import date, timedelta
from zoneinfo import ZoneInfo

# Initial India beta. Per-user timezone selection is a future profile setting.
BETA_ZONE = 'Asia/Kolkata'


def summarize(counts, today):
    counts = {day: count for day, count in counts.items() if day <= today and count > 0}
    days = sorted(counts)
    longest = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous is not None and day - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    cursor = today if today in counts else today - timedelta(days=1)
    current = 0
    while cursor in counts:
        current += 1
        cursor -= timedelta(days=1)
    start = today - timedelta(days=364)
    monday = start - timedelta(days=start.weekday())
    weeks = []
    while monday <= today:
        cells = []
        month = ''
        for offset in range(7):
            day = monday + timedelta(days=offset)
            if day < start or day > today:
                cells.append(None)
                continue
            if day.day == 1 or day == start:
                month = day.strftime('%b')
            n = counts.get(day, 0)
            cells.append({'date': day.isoformat(), 'label': day.strftime('%d %b %Y') + f' · {n} activities', 'count': n, 'level': min(n, 4)})
        weeks.append({'month': month, 'cells': cells})
        monday += timedelta(days=7)
    return {'current': current, 'longest': longest, 'active_days': sum(day >= start for day in days),
            'today_count': counts.get(today, 0), 'weeks': weeks,
            'year_total': sum(n for day,n in counts.items() if day >= start),
            'badges': [{'days': n, 'earned': longest >= n} for n in (3, 7, 14, 30, 60, 100, 365)],
            'next_milestone': next((n for n in (3, 7, 14, 30, 60, 100, 365) if current < n), None)}


def activity_for(user):
    from django.utils import timezone
    from library.models import Entry, EpisodeLog
    zone = ZoneInfo(BETA_ZONE)
    today = timezone.now().astimezone(zone).date()
    counts = Counter()
    completions = Entry.objects.filter(user=user, status=Entry.Status.WATCHED, completed_at__isnull=False).values_list('completed_at', flat=True)
    episodes = EpisodeLog.objects.filter(entry__user=user).values_list('logged_at', flat=True)
    for timestamps in (completions, episodes):
        for stamp in timestamps.iterator():
            counts[stamp.astimezone(zone).date()] += 1
    return summarize(counts, today)
