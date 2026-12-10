from accounts.models import Perfil
from .models import EvolucaoCarga, Exercicio, RotinaExercicio, RotinaTreino


def calcular_imc(perfil):
    if not perfil or not perfil.peso or not perfil.altura or perfil.altura <= 0:
        return None

    altura_metros = perfil.altura / 100 if perfil.altura > 3 else perfil.altura
    return round(perfil.peso / (altura_metros ** 2), 2)


def calcular_evolucao_exercicio(usuario, exercicio):
    registros = list(
        EvolucaoCarga.objects.filter(usuario=usuario, exercicio=exercicio).order_by('data', 'id')
    )

    if not registros:
        return {
            'exercicio': exercicio,
            'total_registros': 0,
            'carga_inicial': None,
            'carga_atual': None,
            'carga_maxima': None,
            'variacao_kg': 0.0,
            'variacao_percentual': 0.0,
            'historico': [],
        }

    carga_inicial = registros[0].carga_kg
    carga_atual = registros[-1].carga_kg
    carga_maxima = max(registro.carga_kg for registro in registros)
    variacao_kg = round(carga_atual - carga_inicial, 2)

    if carga_inicial > 0:
        variacao_percentual = round(((carga_atual - carga_inicial) / carga_inicial) * 100, 1)
    else:
        variacao_percentual = 0.0

    return {
        'exercicio': exercicio,
        'total_registros': len(registros),
        'carga_inicial': carga_inicial,
        'carga_atual': carga_atual,
        'carga_maxima': carga_maxima,
        'variacao_kg': variacao_kg,
        'variacao_percentual': variacao_percentual,
        'historico': registros,
    }


def calcular_progresso_usuario(usuario):
    perfil = Perfil.objects.filter(usuario=usuario).first()
    total_rotinas = RotinaTreino.objects.filter(usuario=usuario).count()
    total_exercicios_planejados = RotinaExercicio.objects.filter(rotina__usuario=usuario).count()
    total_registros_carga = EvolucaoCarga.objects.filter(usuario=usuario).count()

    exercicios_com_registro = Exercicio.objects.filter(
        evolucoes_carga__usuario=usuario
    ).distinct().order_by('nome')

    evolucao_por_exercicio = [
        calcular_evolucao_exercicio(usuario, exercicio)
        for exercicio in exercicios_com_registro
    ]

    variacoes_validas = [
        item['variacao_percentual']
        for item in evolucao_por_exercicio
        if item['total_registros'] >= 2
    ]

    if variacoes_validas:
        progresso_medio_percentual = round(sum(variacoes_validas) / len(variacoes_validas), 1)
    else:
        progresso_medio_percentual = 0.0

    return {
        'perfil': perfil,
        'imc': calcular_imc(perfil),
        'total_rotinas': total_rotinas,
        'total_exercicios_planejados': total_exercicios_planejados,
        'total_registros_carga': total_registros_carga,
        'progresso_medio_percentual': progresso_medio_percentual,
        'evolucao_por_exercicio': evolucao_por_exercicio,
    }