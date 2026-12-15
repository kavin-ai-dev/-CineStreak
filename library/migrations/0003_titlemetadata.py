from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('library','0002_review')]
    operations = [migrations.CreateModel(name='TitleMetadata', fields=[
        ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
        ('kind',models.CharField(max_length=5,choices=[('movie','Movie'),('tv','Series')])),
        ('tmdb_id',models.PositiveIntegerField()), ('title',models.CharField(max_length=300)),
        ('poster',models.CharField(max_length=200,blank=True)), ('year',models.CharField(max_length=4,blank=True)),
        ('genres',models.JSONField(default=list)), ('language',models.CharField(max_length=12,blank=True)),
    ],options={'constraints':[models.UniqueConstraint(fields=['kind','tmdb_id'],name='cinema_catalog_title')]})]
