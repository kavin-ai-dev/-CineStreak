from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('library','0004_premiereinterest')]
    operations = [migrations.CreateModel(name='CloudRankSnapshot', fields=[
        ('kind',models.CharField(choices=[('movie','Movie'),('tv','Series')],max_length=5,primary_key=True,serialize=False)),
        ('payload',models.JSONField()),('updated_at',models.DateTimeField(auto_now=True)),
    ])]
