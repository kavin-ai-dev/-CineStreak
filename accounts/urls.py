from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from . import views, social, community56, network57, tour59, chat70, watch71, safety90, watching92

app_name = 'accounts'
urlpatterns = [
    path('safety/', safety90.blocks, name='blocks'),
    path('safety/<int:pk>/', safety90.block_action, name='block_action'),
    path('watch/<int:pk>/', watch71.plans, name='watch_plans'),
    path('watch/action/<int:pk>/', watch71.action, name='watch_action'),
    path('messages/', chat70.inbox, name='chat_inbox'),
    path('messages/<int:pk>/', chat70.thread, name='chat_thread'),
    path('tour/finish/', tour59.finish, name='tour_finish'),
    path('people/', network57.people, name='people'),
    path('people/privacy/', network57.directory_privacy, name='directory_privacy'),
    path('people/avatar/<int:pk>/', network57.directory_avatar, name='directory_avatar'),
    path('favourite/<str:kind>/<int:tmdb_id>/', network57.favourite, name='favourite'),
    path('profile/showcase/', community56.edit_showcase, name='showcase'),
    path('profile/avatar/<int:pk>/', community56.avatar, name='avatar56'),
    path('community/', community56.feed, name='community'),
    path('community/<int:pk>/', community56.discussion, name='discussion'),
    path('community/<int:pk>/action/', community56.post_action, name='post_action'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html', redirect_authenticated_user=True, next_page=reverse_lazy('accounts:dashboard')), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page=reverse_lazy('accounts:login')), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/art/', watching92.choose_art, name='choose_art92'),
    path('circle/', social.circle, name='circle'),
    path('circle/member/<int:pk>/', social.member, name='member'),
    path('circle/member/<int:pk>/action/', social.relationship, name='relationship'),
    path('circle/privacy/', social.privacy, name='social_privacy'),
    path('notifications/', social.inbox, name='inbox'),
    path('notifications/read/', social.read_inbox, name='read_inbox'),
    path('settings/', views.settings_page, name='settings'),
    path('profile/edit/', views.edit_profile, name='edit'),
]
