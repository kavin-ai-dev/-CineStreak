from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse
from django.views.decorators.http import require_safe

@require_safe
def health(request):
    response = HttpResponse('ok', content_type='text/plain')
    response['Cache-Control'] = 'no-store'
    return response

urlpatterns = [path('healthz/',health,name='health97'),path('cinema/',include('library.urls')),path('accounts/',include('accounts.urls')),path('admin/',admin.site.urls),path('',include('core.urls'))]
