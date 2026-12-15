from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0006_tour59'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(
        name='CinemaMessage',
        fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('body', models.CharField(max_length=1000)),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('friendship', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='chat_messages', to='accounts.friendship')),
            ('sender', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cinema_messages', to=settings.AUTH_USER_MODEL)),
        ], options={'ordering':['-created_at','-pk'], 'indexes':[models.Index(fields=['friendship','-created_at'], name='cs70_chat_time')]},
    )]
