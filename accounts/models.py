from django.conf import settings
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_profile')
    display_name = models.CharField(max_length=60, blank=True)
    bio = models.CharField(max_length=280, blank=True)
    favorite_genres = models.CharField(max_length=120, blank=True)
    favorite_titles = models.CharField(max_length=240, blank=True)
    tour_completed = models.BooleanField(default=False)
    art_entry = models.ForeignKey("library.Entry", blank=True, null=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.display_name or self.user.get_username()


class Friendship(models.Model):
    low = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    high = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['low', 'high'], name='cinema_friend_pair'),
            models.CheckConstraint(condition=models.Q(low__lt=models.F('high')), name='cinema_friend_order'),
            models.CheckConstraint(condition=models.Q(requester=models.F('low')) | models.Q(requester=models.F('high')), name='cinema_friend_requester'),
        ]

class SocialPrivacy(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='social_privacy')
    share_viewing = models.BooleanField(default=False)
    share_identity = models.BooleanField(default=False)
    discoverable = models.BooleanField(default=False)

class SocialNotice(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='social_notices')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    event = models.CharField(max_length=12, choices=[('request','Friend request'),('accepted','Request accepted')])
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    class Meta:
        ordering = ['-created_at','-pk']
        indexes = [models.Index(fields=['recipient','read'], name='cinema_notice_inbox')]


class ProfileShowcase(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='showcase')
    avatar = models.BinaryField(default=bytes, blank=True, editable=False)
    favorites = models.ManyToManyField('library.Entry', blank=True, related_name='+')
    catalog_favorites = models.ManyToManyField('library.TitleMetadata', blank=True, related_name='+')
    share_watchlist = models.BooleanField(default=False)

class CinemaPost(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_posts')
    body = models.CharField(max_length=1500)
    title = models.ForeignKey('library.Entry', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    friends_only = models.BooleanField(default=False)
    spoiler = models.BooleanField(default=False)
    pinned = models.BooleanField(default=False)
    moderation_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [models.UniqueConstraint(fields=['author'], condition=models.Q(pinned=True), name='cs56_one_pin')]

class PostLike(models.Model):
    post = models.ForeignKey(CinemaPost, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    class Meta:
        constraints = [models.UniqueConstraint(fields=['post','user'], name='cs56_unique_like')]

class PostComment(models.Model):
    post = models.ForeignKey(CinemaPost, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    body = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['created_at','pk']

class PostReport(models.Model):
    post = models.ForeignKey(CinemaPost, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    reason = models.CharField(max_length=300)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['post','reporter'], name='cs56_unique_report')]


class CinemaMessage(models.Model):
    # Deleting a connection also deletes its conversation.
    friendship = models.ForeignKey(Friendship, on_delete=models.CASCADE, related_name='chat_messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_messages')
    body = models.CharField(max_length=1000)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['friendship', '-created_at'], name='cs70_chat_time')]


class WatchPlan(models.Model):
    friendship = models.ForeignKey(Friendship, on_delete=models.CASCADE, related_name='watch_plans')
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    title = models.CharField(max_length=150)
    mode = models.CharField(max_length=7, choices=[('duo','Watch together'),('theatre','Theatre outing')])
    date = models.DateField(null=True, blank=True)
    accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at','-pk']


class WatchCheckin(models.Model):
    plan = models.ForeignKey(WatchPlan, on_delete=models.CASCADE, related_name='checkins')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    day = models.DateField()
    class Meta:
        constraints = [models.UniqueConstraint(fields=['plan','user','day'],name='cs71_one_daily_checkin')]


class UserBlock(models.Model):
    blocker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocks_made')
    blocked = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocks_received')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['blocker','blocked'], name='cs90_unique_block'), models.CheckConstraint(condition=~models.Q(blocker=models.F('blocked')), name='cs90_no_self_block')]


class VerifiedRecoveryEmail(models.Model):
    # Existing auth.User.email is intentionally NOT trusted or backfilled.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='verified_recovery_email')
    email = models.EmailField(max_length=254, unique=True)
    verified_at = models.DateTimeField(auto_now=True)


class RecoveryChallenge(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    purpose = models.CharField(max_length=8, choices=[('link','Link email'),('reset','Reset password')])
    email = models.EmailField(max_length=254)
    nonce = models.CharField(max_length=64)
    digest = models.CharField(max_length=64)
    binding = models.CharField(max_length=64)
    credential = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    sent_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    window_started = models.DateTimeField()
    sends = models.PositiveSmallIntegerField(default=1)
    used = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user','purpose'], name='cs993_challenge_purpose')]


class RecoveryRate(models.Model):
    # Two fixed global buckets, not one database record per supplied address.
    key = models.CharField(max_length=32, primary_key=True)
    window_started = models.DateTimeField()
    hits = models.PositiveIntegerField(default=0)


class SignupChallenge(models.Model):
    # HMAC of the normalized address; pending addresses are not stored in plaintext.
    key = models.CharField(max_length=64, primary_key=True)
    nonce = models.CharField(max_length=64)
    digest = models.CharField(max_length=64)
    binding = models.CharField(max_length=64)
    sent_at = models.DateTimeField()
    expires_at = models.DateTimeField(db_index=True)
    window_started = models.DateTimeField()
    sends = models.PositiveSmallIntegerField(default=1)
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)


class OfflineRecoveryCodes(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='offline_recovery_codes')
    digests = models.JSONField(default=list)
