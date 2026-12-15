from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('accounts','0005_network57')]
    operations = [migrations.AddField(model_name='profile',name='tour_completed',field=models.BooleanField(default=False))]
