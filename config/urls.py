from django.urls import include, path
from django.contrib.auth import views as auth_views
urlpatterns = [path('entrar/', auth_views.LoginView.as_view(), name='login'), path('sair/', auth_views.LogoutView.as_view(), name='logout'), path('', include('gestao.urls'))]
