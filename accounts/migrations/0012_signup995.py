from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts','0011_recovery993')]
    operations = [migrations.CreateModel(name='SignupChallenge', fields=[
        ('key',models.CharField(max_length=64,primary_key=True,serialize=False)),
        ('nonce',models.CharField(max_length=64)),
        ('digest',models.CharField(max_length=64)),
        ('binding',models.CharField(max_length=64)),
        ('sent_at',models.DateTimeField()),
        ('expires_at',models.DateTimeField(db_index=True)),
        ('window_started',models.DateTimeField()),
        ('sends',models.PositiveSmallIntegerField(default=1)),
        ('attempts',models.PositiveSmallIntegerField(default=0)),
        ('used',models.BooleanField(default=False)),
    ])]
