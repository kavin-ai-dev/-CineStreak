from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('accounts','0010_profile_art92'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name="cinemamessage", name="read", field=models.BooleanField(default=True), preserve_default=False),
        migrations.AlterField(model_name="cinemamessage", name="read", field=models.BooleanField(default=False)),
        migrations.CreateModel(name='VerifiedRecoveryEmail', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('email', models.EmailField(max_length=254, unique=True)),
            ('verified_at', models.DateTimeField(auto_now=True)),
            ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='verified_recovery_email', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='RecoveryChallenge', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('purpose', models.CharField(choices=[('link','Link email'),('reset','Reset password')], max_length=8)),
            ('email', models.EmailField(max_length=254)),
            ('nonce', models.CharField(max_length=64)), ('digest', models.CharField(max_length=64)),
            ('binding', models.CharField(max_length=64)), ('credential', models.CharField(max_length=64)),
            ('expires_at', models.DateTimeField()), ('sent_at', models.DateTimeField()),
            ('attempts', models.PositiveSmallIntegerField(default=0)), ('window_started', models.DateTimeField()),
            ('sends', models.PositiveSmallIntegerField(default=1)), ('used', models.BooleanField(default=False)),
            ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
        ], options={'constraints':[models.UniqueConstraint(fields=('user','purpose'), name='cs993_challenge_purpose')]}),
        migrations.CreateModel(name='RecoveryRate', fields=[
            ('key', models.CharField(max_length=32, primary_key=True, serialize=False)),
            ('window_started', models.DateTimeField()), ('hits', models.PositiveIntegerField(default=0)),
        ]),
    ]
