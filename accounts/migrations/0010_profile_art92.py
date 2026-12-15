from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[('accounts','0009_safety90'),('library','0004_premiereinterest')]
    operations=[migrations.AddField(model_name='profile',name='art_entry',field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name='+',to='library.entry'))]
