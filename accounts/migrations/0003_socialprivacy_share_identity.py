from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('accounts','0002_social')]
    operations=[migrations.AddField(model_name='socialprivacy',name='share_identity',field=models.BooleanField(default=False))]
