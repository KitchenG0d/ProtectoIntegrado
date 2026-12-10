from django.urls import path
from . import views
from django.conf import settings
from django.contrib.staticfiles.urls import static
"""from .startup import limpiar_sesiones

limpiar_sesiones()
"""
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Usuarios
    path('usuarios/crear/', views.crear_usuario, name='crear_usuario'),
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/editar/<int:pk>/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/eliminar/<int:pk>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('usuarios/cambiar-password/<int:pk>/', views.cambiar_password_usuario, name='cambiar_password_usuario'),

    path('trabajos/crear/', views.crear_trabajo, name='crear_trabajo'),
    path('trabajos/', views.listar_trabajos, name='listar_trabajos'),
    path('trabajos/editar/<int:pk>/', views.editar_trabajo, name='editar_trabajo'),
    path('trabajos/eliminar/<int:pk>/', views.eliminar_trabajo, name='eliminar_trabajo'),

    path('cotizaciones/crear/', views.crear_cotizacion, name='crear_cotizacion'),
    path('cotizaciones/', views.listar_cotizacion, name='listar_cotizacion'),

    path('', views.login_view, name='index'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
