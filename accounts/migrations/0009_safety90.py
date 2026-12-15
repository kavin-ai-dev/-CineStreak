from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0008_watch71'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='cinemapost', name='moderation_hidden', field=models.BooleanField(default=False)),
        migrations.AddField(model_name='postreport', name='resolved_at', field=models.DateTimeField(null=True, blank=True)),
        migrations.CreateModel(name='UserBlock', fields=[
            ('id',models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('blocker',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='blocks_made',to=settings.AUTH_USER_MODEL)),
            ('blocked',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='blocks_received',to=settings.AUTH_USER_MODEL)),
        ],options={'constraints':[models.UniqueConstraint(fields=['blocker','blocked'],name='cs90_unique_block'),models.CheckConstraint(condition=~models.Q(blocker=models.F('blocked')),name='cs90_no_self_block')]}),
    ]
