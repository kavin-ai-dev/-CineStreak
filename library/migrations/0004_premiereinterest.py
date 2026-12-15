from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[('library','0003_titlemetadata'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='PremiereInterest',fields=[
        ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
        ('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='premiere_interests',to=settings.AUTH_USER_MODEL)),
        ('kind',models.CharField(max_length=5,choices=[('movie','Movie'),('tv','Series')])),
        ('tmdb_id',models.PositiveIntegerField()),('title',models.CharField(max_length=300)),('release_date',models.DateField()),
        ('vote',models.CharField(max_length=8,blank=True,choices=[('yes','Definitely watching'),('maybe','Waiting for reviews'),('no','Not interested')])),
        ('following',models.BooleanField(default=False)),
    ],options={'constraints':[models.UniqueConstraint(fields=['user','kind','tmdb_id'],name='premiere_unique_interest'),models.CheckConstraint(condition=models.Q(kind__in=['movie','tv'],tmdb_id__gt=0,vote__in=['','yes','maybe','no']),name='premiere_valid_interest')], 'indexes':[models.Index(fields=['kind','tmdb_id'],name='premiere_title_idx')]})]
