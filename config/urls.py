from django.urls import include, path
from django.contrib.auth import views as auth_views
from django.db import connection, DatabaseError
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def healthz(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return JsonResponse({'status': 'down'}, status=503)
    return JsonResponse({'status': 'up'})


urlpatterns = [
    path('healthz/', healthz, name='healthz'),
    path('entrar/', auth_views.LoginView.as_view(), name='login'),
    path('sair/', auth_views.LogoutView.as_view(), name='logout'),
    path('', include('gestao.urls')),
]
