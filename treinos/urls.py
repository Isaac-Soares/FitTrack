from django.urls import path
from . import views
from . import relatorios

app_name = 'treinos'

urlpatterns = [
    path('', views.lista_treinos, name='lista'),
    path('novo/', views.criar_treino, name='criar'),
    path('progresso/', views.progresso, name='progresso'),
    path('relatorio/', relatorios.relatorio, name='relatorio'),
    path('carga/registrar/', views.registrar_carga, name='registrar_carga'),
    path('api/rotinas/', views.rotinas_json, name='rotinas_json'),
    path('<int:rotina_id>/', views.detalhe_treino, name='detalhe'),
    path('<int:rotina_id>/editar/', views.editar_treino, name='editar'),
    path('<int:rotina_id>/excluir/', views.excluir_treino, name='excluir'),
    path(
        '<int:rotina_id>/exercicios/adicionar/',
        views.adicionar_exercicio_rotina,
        name='adicionar_exercicio',
    ),
    path(
        'exercicios/<int:item_id>/editar/',
        views.editar_exercicio_rotina,
        name='editar_exercicio',
    ),
    path(
        'exercicios/<int:item_id>/remover/',
        views.remover_exercicio_rotina,
        name='remover_exercicio',
    ),
]
