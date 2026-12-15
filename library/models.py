from django.conf import settings
from django.db import models

class Entry(models.Model):
    class Kind(models.TextChoices):
        MOVIE = 'movie', 'Movie'
        TV = 'tv', 'Series'
    class Status(models.TextChoices):
        PLANNED = 'planned', 'Watchlist'
        WATCHING = 'watching', 'Watching'
        WATCHED = 'watched', 'Completed'
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_entries')
    kind = models.CharField(max_length=5, choices=Kind.choices)
    tmdb_id = models.PositiveIntegerField()
    title = models.CharField(max_length=300)
    poster = models.CharField(max_length=200, blank=True)
    year = models.CharField(max_length=4, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PLANNED)
    updated = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user','kind','tmdb_id'], name='unique_cinema_entry')]
        ordering = ['-updated']

class EpisodeLog(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE, related_name='episodes')
    season = models.PositiveIntegerField()
    episode = models.PositiveIntegerField()
    logged_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['entry','season','episode'], name='unique_cinema_episode')]


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_reviews')
    kind = models.CharField(max_length=5, choices=Entry.Kind.choices)
    tmdb_id = models.PositiveIntegerField()
    rating = models.PositiveSmallIntegerField()
    body = models.CharField(max_length=1500, blank=True)
    spoiler = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user','kind','tmdb_id'], name='unique_cinema_review'),
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name='cinema_review_rating_range'),
            models.CheckConstraint(condition=models.Q(kind__in=['movie','tv'], tmdb_id__gt=0), name='cinema_review_valid_title'),
        ]
        indexes = [models.Index(fields=['kind','tmdb_id','-updated_at'], name='cinema_review_title_idx')]


class TitleMetadata(models.Model):
    """Public catalog attributes only; no viewing or reviewer identity."""
    kind = models.CharField(max_length=5, choices=Entry.Kind.choices)
    tmdb_id = models.PositiveIntegerField()
    title = models.CharField(max_length=300)
    poster = models.CharField(max_length=200, blank=True)
    year = models.CharField(max_length=4, blank=True)
    genres = models.JSONField(default=list)
    language = models.CharField(max_length=12, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['kind','tmdb_id'], name='cinema_catalog_title')]


class PremiereInterest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='premiere_interests')
    kind = models.CharField(max_length=5, choices=Entry.Kind.choices)
    tmdb_id = models.PositiveIntegerField()
    title = models.CharField(max_length=300)
    release_date = models.DateField()
    vote = models.CharField(max_length=8, blank=True, choices=[('yes','Definitely watching'),('maybe','Waiting for reviews'),('no','Not interested')])
    following = models.BooleanField(default=False)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user','kind','tmdb_id'],name='premiere_unique_interest'),models.CheckConstraint(condition=models.Q(kind__in=['movie','tv'],tmdb_id__gt=0,vote__in=['','yes','maybe','no']),name='premiere_valid_interest')]
        indexes = [models.Index(fields=['kind','tmdb_id'],name='premiere_title_idx')]


class CloudRankSnapshot(models.Model):
    """Public chart data stored durably, not account or viewing information."""
    kind = models.CharField(max_length=5, primary_key=True, choices=Entry.Kind.choices)
    payload = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)
