from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Entry', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('kind', models.CharField(choices=[('movie','Movie'),('tv','Series')], max_length=5)),
            ('tmdb_id', models.PositiveIntegerField()), ('title', models.CharField(max_length=300)),
            ('poster', models.CharField(blank=True,max_length=200)), ('year', models.CharField(blank=True,max_length=4)),
            ('status', models.CharField(choices=[('planned','Watchlist'),('watching','Watching'),('watched','Completed')], default='planned',max_length=8)),
            ('updated', models.DateTimeField(auto_now=True)), ('completed_at', models.DateTimeField(blank=True,null=True)),
            ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='cinema_entries',to=settings.AUTH_USER_MODEL)),
        ], options={'ordering':['-updated'],'constraints':[models.UniqueConstraint(fields=('user','kind','tmdb_id'),name='unique_cinema_entry')]}),
        migrations.CreateModel(name='EpisodeLog', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('season', models.PositiveIntegerField()), ('episode', models.PositiveIntegerField()), ('logged_at', models.DateTimeField(auto_now_add=True)),
            ('entry', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='episodes',to='library.entry')),
        ], options={'constraints':[models.UniqueConstraint(fields=('entry','season','episode'),name='unique_cinema_episode')]}),
    ]
