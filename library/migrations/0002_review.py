from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('library','0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='Review', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('kind', models.CharField(choices=[('movie','Movie'),('tv','Series')],max_length=5)),
        ('tmdb_id', models.PositiveIntegerField()),
        ('rating', models.PositiveSmallIntegerField()),
        ('body', models.CharField(blank=True,max_length=1500)),
        ('spoiler',models.BooleanField(default=False)),
        ('created_at',models.DateTimeField(auto_now_add=True)),
        ('updated_at',models.DateTimeField(auto_now=True)),
        ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='cinema_reviews',to=settings.AUTH_USER_MODEL)),
    ], options={'constraints':[
        models.UniqueConstraint(fields=('user','kind','tmdb_id'),name='unique_cinema_review'),
        models.CheckConstraint(condition=models.Q(rating__gte=1,rating__lte=5),name='cinema_review_rating_range'),
        models.CheckConstraint(condition=models.Q(kind__in=['movie','tv'],tmdb_id__gt=0),name='cinema_review_valid_title'),
    ],'indexes':[models.Index(fields=['kind','tmdb_id','-updated_at'],name='cinema_review_title_idx')]})]
