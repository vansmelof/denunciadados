from django.urls import path
from . import views

urlpatterns = [
    # Denúncias
    path('denuncias/', views.lista_denuncias, name='lista_denuncias'),
    path('denuncias/nova/', views.nova_denuncia, name='nova_denuncia'),
    path('denuncias/<int:id>/', views.detalhe_denuncia, name='detalhe_denuncia'),
    path('denuncias/<int:id>/editar/', views.editar_denuncia, name='editar_denuncia'),
    path('denuncias/<int:id>/excluir/', views.excluir_denuncia, name='excluir_denuncia'),

    # API
    path('api/denuncias/', views.APIDenunciaView.as_view(), name='api_denuncia'),

    # Empresas
    path('empresas/', views.lista_empresas, name='lista_empresas'),
    path('empresas/nova/', views.nova_empresa, name='nova_empresa'),
]