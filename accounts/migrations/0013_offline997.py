from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('accounts', '0012_signup995'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='OfflineRecoveryCodes', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('digests', models.JSONField(default=list)),
        ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='offline_recovery_codes', to=settings.AUTH_USER_MODEL)),
    ])]
