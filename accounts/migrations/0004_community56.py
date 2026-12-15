from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies=[('accounts','0003_socialprivacy_share_identity'),('library','0003_titlemetadata'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='ProfileShowcase',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('avatar',models.BinaryField(blank=True,default=bytes,editable=False)),
            ('share_watchlist',models.BooleanField(default=False)),
            ('user',models.OneToOneField(on_delete=deletion.CASCADE,related_name='showcase',to=settings.AUTH_USER_MODEL)),
            ('favorites',models.ManyToManyField(blank=True,related_name='+',to='library.entry'))]),
        migrations.CreateModel(name='CinemaPost',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('body',models.CharField(max_length=1500)),('friends_only',models.BooleanField(default=False)),('spoiler',models.BooleanField(default=False)),('pinned',models.BooleanField(default=False)),('created_at',models.DateTimeField(auto_now_add=True)),
            ('author',models.ForeignKey(on_delete=deletion.CASCADE,related_name='cinema_posts',to=settings.AUTH_USER_MODEL)),
            ('title',models.ForeignKey(blank=True,null=True,on_delete=deletion.SET_NULL,related_name='+',to='library.entry'))],options={'ordering':['-created_at','-pk'],'constraints':[models.UniqueConstraint(fields=['author'],condition=models.Q(pinned=True),name='cs56_one_pin')]}),
        migrations.CreateModel(name='PostLike',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('post',models.ForeignKey(on_delete=deletion.CASCADE,related_name='likes',to='accounts.cinemapost')),
            ('user',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL))],options={'constraints':[models.UniqueConstraint(fields=['post','user'],name='cs56_unique_like')]}),
        migrations.CreateModel(name='PostComment',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('body',models.CharField(max_length=500)),('created_at',models.DateTimeField(auto_now_add=True)),
            ('post',models.ForeignKey(on_delete=deletion.CASCADE,related_name='comments',to='accounts.cinemapost')),
            ('author',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL))],options={'ordering':['created_at','pk']}),
        migrations.CreateModel(name='PostReport',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('reason',models.CharField(max_length=300)),('created_at',models.DateTimeField(auto_now_add=True)),
            ('post',models.ForeignKey(on_delete=deletion.CASCADE,related_name='reports',to='accounts.cinemapost')),
            ('reporter',models.ForeignKey(on_delete=deletion.CASCADE,related_name='+',to=settings.AUTH_USER_MODEL))],options={'constraints':[models.UniqueConstraint(fields=['post','reporter'],name='cs56_unique_report')]})]
