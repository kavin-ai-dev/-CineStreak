from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0007_chat70'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='WatchPlan',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('title',models.CharField(max_length=150)),
            ('mode',models.CharField(max_length=7,choices=[('duo','Watch together'),('theatre','Theatre outing')])),
            ('date',models.DateField(null=True,blank=True)),
            ('accepted',models.BooleanField(default=False)),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('creator',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
            ('friendship',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='watch_plans',to='accounts.friendship')),
        ],options={'ordering':['-created_at','-pk']}),
        migrations.CreateModel(name='WatchCheckin',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('day',models.DateField()),
            ('plan',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='checkins',to='accounts.watchplan')),
            ('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
        ],options={'constraints':[models.UniqueConstraint(fields=['plan','user','day'],name='cs71_one_daily_checkin')]}),
    ]
