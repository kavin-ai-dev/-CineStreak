from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Friendship', fields=[
            ('id',models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('accepted',models.BooleanField(default=False)), ('created_at',models.DateTimeField(auto_now_add=True)),
            ('low',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
            ('high',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
            ('requester',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
        ],options={'constraints':[
            models.UniqueConstraint(fields=['low','high'],name='cinema_friend_pair'),
            models.CheckConstraint(condition=models.Q(low__lt=models.F('high')),name='cinema_friend_order'),
            models.CheckConstraint(condition=models.Q(requester=models.F('low')) | models.Q(requester=models.F('high')),name='cinema_friend_requester'),
        ]}),
        migrations.CreateModel(name='SocialPrivacy',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('share_viewing',models.BooleanField(default=False)),
            ('user',models.OneToOneField(on_delete=deletion.CASCADE,related_name='social_privacy',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='SocialNotice',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('event',models.CharField(choices=[('request','Friend request'),('accepted','Request accepted')],max_length=12)),
            ('created_at',models.DateTimeField(auto_now_add=True)), ('read',models.BooleanField(default=False)),
            ('actor',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL)),
            ('recipient',models.ForeignKey(on_delete=deletion.CASCADE,related_name='social_notices',to=settings.AUTH_USER_MODEL)),
        ],options={'ordering':['-created_at','-pk'],'indexes':[models.Index(fields=['recipient','read'],name='cinema_notice_inbox')]}),
    ]
