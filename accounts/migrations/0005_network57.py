from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('accounts','0004_community56'), ('library','0003_titlemetadata')]
    operations = [
        migrations.AddField(model_name='socialprivacy', name='discoverable', field=models.BooleanField(default=False)),
        migrations.AddField(model_name='profileshowcase', name='catalog_favorites', field=models.ManyToManyField(blank=True, related_name='+', to='library.titlemetadata')),
    ]
