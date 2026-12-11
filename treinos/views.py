from datetime import date
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .models import EvolucaoCarga, Exercicio, RotinaExercicio, RotinaTreino
from .wger import garantir_catalogo
from .services import calcular_evolucao_exercicio, calcular_progresso_usuario


def _converter_inteiro_positivo(valor):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None
    return numero if numero > 0 else None


def _converter_float_nao_negativo(valor):
    try:
        numero = float(str(valor).replace(',', '.'))
    except (TypeError, ValueError):
        return None
    return numero if numero >= 0 else None


def _converter_data(valor):
    if not valor:
        return timezone.localdate()
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


@login_required
def lista_treinos(request):
    dia_semana = request.GET.get('dia_semana', '').strip()
    grupo_muscular = request.GET.get('grupo_muscular', '').strip()

    rotinas = RotinaTreino.objects.filter(usuario=request.user).prefetch_related('itens__exercicio')

    if dia_semana:
        rotinas = rotinas.filter(dia_semana__iexact=dia_semana)

    if grupo_muscular:
        rotinas = rotinas.filter(exercicios__grupo_muscular__icontains=grupo_muscular).distinct()

    filtros_ativos = bool(dia_semana or grupo_muscular)
    mensagem = ''
    if filtros_ativos and not rotinas.exists():
        mensagem = 'Nenhum treino encontrado para estes critérios.'

    grupos_musculares = (
        Exercicio.objects.values_list('grupo_muscular', flat=True).distinct().order_by('grupo_muscular')
    )

    contexto = {
        'rotinas': rotinas,
        'dias_semana': RotinaTreino.DIAS_SEMANA,
        'grupos_musculares': grupos_musculares,
        'filtro_dia_semana': dia_semana,
        'filtro_grupo_muscular': grupo_muscular,
        'mensagem': mensagem,
    }
    return render(request, 'treinos/lista.html', contexto)


@login_required
def criar_treino(request):
    if request.method == 'POST':
        nome = request.POST.get('nome', '').strip()
        dia_semana = request.POST.get('dia_semana', '').strip()

        if not nome or not dia_semana:
            contexto = {
                'erro': 'Preencha o nome do treino e o dia da semana.',
                'dias_semana': RotinaTreino.DIAS_SEMANA,
                'nome': nome,
                'dia_semana': dia_semana,
            }
            return render(request, 'treinos/form_treino.html', contexto)

        rotina = RotinaTreino.objects.create(
            usuario=request.user,
            nome=nome,
            dia_semana=dia_semana,
        )
        return redirect('treinos:detalhe', rotina_id=rotina.id)

    return render(
        request,
        'treinos/form_treino.html',
        {'dias_semana': RotinaTreino.DIAS_SEMANA},
    )


@login_required
def detalhe_treino(request, rotina_id):
    rotina = get_object_or_404(RotinaTreino, pk=rotina_id, usuario=request.user)
    itens = rotina.itens.select_related('exercicio').all()
    exercicios_disponiveis = Exercicio.objects.all()

    itens_com_evolucao = [
        {
            'item': item,
            'evolucao': calcular_evolucao_exercicio(request.user, item.exercicio),
        }
        for item in itens
    ]

    contexto = {
        'rotina': rotina,
        'itens_com_evolucao': itens_com_evolucao,
        'exercicios_disponiveis': exercicios_disponiveis,
    }
    return render(request, 'treinos/detalhe.html', contexto)


@login_required
def editar_treino(request, rotina_id):
    rotina = get_object_or_404(RotinaTreino, pk=rotina_id, usuario=request.user)

    if request.method == 'POST':
        nome = request.POST.get('nome', '').strip()
        dia_semana = request.POST.get('dia_semana', '').strip()

        if not nome or not dia_semana:
            contexto = {
                'rotina': rotina,
                'erro': 'Preencha o nome do treino e o dia da semana.',
                'dias_semana': RotinaTreino.DIAS_SEMANA,
                'nome': nome,
                'dia_semana': dia_semana,
            }
            return render(request, 'treinos/form_treino.html', contexto)

        rotina.nome = nome
        rotina.dia_semana = dia_semana
        rotina.save()
        return redirect('treinos:detalhe', rotina_id=rotina.id)

    contexto = {
        'rotina': rotina,
        'dias_semana': RotinaTreino.DIAS_SEMANA,
        'nome': rotina.nome,
        'dia_semana': rotina.dia_semana,
    }
    return render(request, 'treinos/form_treino.html', contexto)


@login_required
def excluir_treino(request, rotina_id):
    rotina = get_object_or_404(RotinaTreino, pk=rotina_id, usuario=request.user)

    if request.method == 'POST':
        rotina.delete()
        return redirect('treinos:lista')

    return render(request, 'treinos/confirmar_exclusao.html', {'rotina': rotina})


@login_required
def adicionar_exercicio_rotina(request, rotina_id):
    rotina = get_object_or_404(RotinaTreino, pk=rotina_id, usuario=request.user)
    garantir_catalogo()
    exercicios_disponiveis = Exercicio.objects.all()

    if request.method == 'POST':
        exercicio_id = request.POST.get('exercicio_id', '').strip()
        nome_exercicio = request.POST.get('nome_exercicio', '').strip()
        grupo_muscular = request.POST.get('grupo_muscular', '').strip()
        wger_id_bruto = request.POST.get('wger_id', '').strip()
        series = _converter_inteiro_positivo(request.POST.get('series'))
        repeticoes = _converter_inteiro_positivo(request.POST.get('repeticoes'))
        carga_bruta = request.POST.get('carga_kg', '').strip()

        if series is None or repeticoes is None:
            contexto = {
                'rotina': rotina,
                'exercicios_disponiveis': exercicios_disponiveis,
                'erro': 'Informe valores válidos para séries e repetições.',
            }
            return render(request, 'treinos/form_exercicio.html', contexto)

        if exercicio_id:
            exercicio = get_object_or_404(Exercicio, pk=exercicio_id)
        else:
            if not nome_exercicio or not grupo_muscular:
                contexto = {
                    'rotina': rotina,
                    'exercicios_disponiveis': exercicios_disponiveis,
                    'erro': 'Selecione um exercício existente ou preencha nome e grupo muscular.',
                }
                return render(request, 'treinos/form_exercicio.html', contexto)

            wger_id = None
            if wger_id_bruto:
                wger_id = _converter_inteiro_positivo(wger_id_bruto)
                if wger_id is None:
                    contexto = {
                        'rotina': rotina,
                        'exercicios_disponiveis': exercicios_disponiveis,
                        'erro': 'O campo wger_id deve ser um número inteiro positivo.',
                    }
                    return render(request, 'treinos/form_exercicio.html', contexto)

            exercicio, _ = Exercicio.objects.get_or_create(
                nome=nome_exercicio,
                grupo_muscular=grupo_muscular,
                defaults={'wger_id': wger_id},
            )

        RotinaExercicio.objects.create(
            rotina=rotina,
            exercicio=exercicio,
            series=series,
            repeticoes=repeticoes,
        )

        if carga_bruta:
            carga_kg = _converter_float_nao_negativo(carga_bruta)
            if carga_kg is not None:
                EvolucaoCarga.objects.create(
                    usuario=request.user,
                    exercicio=exercicio,
                    data=timezone.localdate(),
                    carga_kg=carga_kg,
                )

        return redirect('treinos:detalhe', rotina_id=rotina.id)

    contexto = {
        'rotina': rotina,
        'exercicios_disponiveis': exercicios_disponiveis,
    }
    return render(request, 'treinos/form_exercicio.html', contexto)


@login_required
def editar_exercicio_rotina(request, item_id):
    item = get_object_or_404(RotinaExercicio, pk=item_id, rotina__usuario=request.user)

    if request.method == 'POST':
        series = _converter_inteiro_positivo(request.POST.get('series'))
        repeticoes = _converter_inteiro_positivo(request.POST.get('repeticoes'))

        if series is None or repeticoes is None:
            contexto = {
                'item': item,
                'rotina': item.rotina,
                'erro': 'Informe valores válidos para séries e repetições.',
            }
            return render(request, 'treinos/editar_exercicio.html', contexto)

        item.series = series
        item.repeticoes = repeticoes
        item.save()
        return redirect('treinos:detalhe', rotina_id=item.rotina.id)

    contexto = {'item': item, 'rotina': item.rotina}
    return render(request, 'treinos/editar_exercicio.html', contexto)


@login_required
def remover_exercicio_rotina(request, item_id):
    item = get_object_or_404(RotinaExercicio, pk=item_id, rotina__usuario=request.user)
    rotina_id = item.rotina.id

    if request.method == 'POST':
        item.delete()
        return redirect('treinos:detalhe', rotina_id=rotina_id)

    return render(request, 'treinos/confirmar_exclusao.html', {'item': item, 'rotina': item.rotina})


@login_required
def registrar_carga(request):
    garantir_catalogo()
    exercicios = Exercicio.objects.all()

    if request.method == 'POST':
        exercicio_id = request.POST.get('exercicio_id', '').strip()
        carga_kg = _converter_float_nao_negativo(request.POST.get('carga_kg'))
        data_registro = _converter_data(request.POST.get('data', '').strip())

        if not exercicio_id or carga_kg is None or data_registro is None:
            contexto = {
                'exercicios': exercicios,
                'erro': 'Selecione um exercício e informe carga e data válidas.',
            }
            return render(request, 'treinos/registrar_carga.html', contexto)

        exercicio = get_object_or_404(Exercicio, pk=exercicio_id)
        EvolucaoCarga.objects.create(
            usuario=request.user,
            exercicio=exercicio,
            data=data_registro,
            carga_kg=carga_kg,
        )
        return redirect('treinos:progresso')

    return render(request, 'treinos/registrar_carga.html', {'exercicios': exercicios})


@login_required
def progresso(request):
    dados_progresso = calcular_progresso_usuario(request.user)
    return render(request, 'treinos/progresso.html', {'progresso': dados_progresso})


@login_required
def rotinas_json(request):
    rotinas = RotinaTreino.objects.filter(usuario=request.user).prefetch_related('itens__exercicio')

    dados = []
    for rotina in rotinas:
        dados.append({
            'id': rotina.id,
            'nome': rotina.nome,
            'dia_semana': rotina.dia_semana,
            'exercicios': [
                {
                    'id': item.exercicio.id,
                    'wger_id': item.exercicio.wger_id,
                    'nome': item.exercicio.nome,
                    'grupo_muscular': item.exercicio.grupo_muscular,
                    'series': item.series,
                    'repeticoes': item.repeticoes,
                }
                for item in rotina.itens.all()
            ],
        })

    return JsonResponse({'usuario': request.user.username, 'rotinas': dados})