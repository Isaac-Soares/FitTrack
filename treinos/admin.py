from django.contrib import admin
from .models import EvolucaoCarga, Exercicio, RotinaExercicio, RotinaTreino


class RotinaExercicioInline(admin.TabularInline):
    model = RotinaExercicio
    extra = 1


@admin.register(Exercicio)
class ExercicioAdmin(admin.ModelAdmin):
    list_display = ('nome', 'grupo_muscular', 'wger_id')
    list_filter = ('grupo_muscular',)
    search_fields = ('nome', 'grupo_muscular')


@admin.register(RotinaTreino)
class RotinaTreinoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'dia_semana', 'usuario', 'criado_em')
    list_filter = ('dia_semana',)
    search_fields = ('nome', 'usuario__username')
    inlines = [RotinaExercicioInline]


@admin.register(RotinaExercicio)
class RotinaExercicioAdmin(admin.ModelAdmin):
    list_display = ('rotina', 'exercicio', 'series', 'repeticoes')


@admin.register(EvolucaoCarga)
class EvolucaoCargaAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'exercicio', 'carga_kg', 'data')
    list_filter = ('data', 'exercicio__grupo_muscular')
    search_fields = ('usuario__username', 'exercicio__nome')