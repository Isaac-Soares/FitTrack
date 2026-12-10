from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import EvolucaoCarga, Exercicio

NOMES_MESES = [
    'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
    'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
]


@login_required
def relatorio(request):
    # filtros que vêm da URL (exercicio/ano)
    exercicio_id = request.GET.get('exercicio', '').strip()
    ano = request.GET.get('ano', '').strip()

    # todos os registros de carga do usuário logado
    todos = EvolucaoCarga.objects.filter(usuario=request.user)
    anos = sorted({registro.data.year for registro in todos}, reverse=True)

    # aplica os filtros
    registros = todos.select_related('exercicio')
    if exercicio_id.isdigit():
        registros = registros.filter(exercicio_id=int(exercicio_id))
    if ano.isdigit():
        registros = registros.filter(data__year=int(ano))

    # agrupa os registros por mês
    meses = {}
    for registro in registros:
        chave = (registro.data.year, registro.data.month)
        if chave not in meses:
            meses[chave] = {
                'periodo': f'{NOMES_MESES[registro.data.month - 1]}/{registro.data.year}',
                'registros': 0,
                'soma': 0,
                'maxima': registro.carga_kg,
            }
        meses[chave]['registros'] += 1
        meses[chave]['soma'] += registro.carga_kg
        if registro.carga_kg > meses[chave]['maxima']:
            meses[chave]['maxima'] = registro.carga_kg

    # monta a lista final, do mês mais recente para o mais antigo
    linhas = []
    for chave in sorted(meses, reverse=True):
        mes = meses[chave]
        mes['media'] = round(mes['soma'] / mes['registros'], 1)
        linhas.append(mes)

    total_registros = sum(linha['registros'] for linha in linhas)
    maior_carga = max((linha['maxima'] for linha in linhas), default=None)

    exercicios = Exercicio.objects.filter(evolucoes_carga__usuario=request.user).distinct()

    contexto = {
        'linhas': linhas,
        'exercicios': exercicios,
        'anos': anos,
        'filtro_exercicio': exercicio_id,
        'filtro_ano': ano,
        'total_registros': total_registros,
        'total_meses': len(linhas),
        'maior_carga': maior_carga,
    }
    return render(request, 'treinos/relatorio.html', contexto)
