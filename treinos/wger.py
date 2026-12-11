"""Integração com a API pública do wger (https://wger.de/api/v2/).

Importa o catálogo de exercícios do wger para a tabela Exercicio.
A leitura não exige autenticação. Toda requisição tem timeout de 5 segundos;
se a API falhar, levantamos WgerIndisponivel e o sistema continua
funcionando com os exercícios já cadastrados (ou cadastro manual).
"""
import requests

from .models import Exercicio

WGER_BASE_URL = 'https://wger.de/api/v2'
TIMEOUT_SEGUNDOS = 5
POR_PAGINA = 100
MAX_PAGINAS = 5  # até 500 exercícios; evita importação infinita
ID_IDIOMA_PT = 7
ID_IDIOMA_EN = 2
MSG_INDISPONIVEL = (
    'O catálogo online de exercícios está temporariamente indisponível. '
    'Tente novamente mais tarde.'
)

CATEGORIAS_PT = {
    'Abs': 'Abdômen',
    'Arms': 'Braços',
    'Back': 'Costas',
    'Calves': 'Panturrilha',
    'Cardio': 'Cardio',
    'Chest': 'Peito',
    'Legs': 'Pernas',
    'Shoulders': 'Ombros',
}


class WgerIndisponivel(Exception):
    """A API do wger não respondeu ou respondeu algo inválido."""


def _get(url, params=None):
    try:
        resposta = requests.get(
            url, params=params, headers={'Accept': 'application/json'},
            timeout=TIMEOUT_SEGUNDOS,
        )
        resposta.raise_for_status()
        return resposta.json()
    except (requests.RequestException, ValueError) as erro:
        raise WgerIndisponivel(MSG_INDISPONIVEL) from erro


def _escolher_nome(traducoes):
    """Prefere o nome em português, depois inglês."""
    for idioma in (ID_IDIOMA_PT, ID_IDIOMA_EN):
        for t in traducoes:
            if t.get('language') == idioma and t.get('name'):
                return t['name']
    return None


def buscar_catalogo():
    """Baixa os exercícios do wger e devolve lista de dicts simples."""
    exercicios = []
    url = f'{WGER_BASE_URL}/exerciseinfo/'
    params = {'limit': POR_PAGINA}
    for _ in range(MAX_PAGINAS):
        dados = _get(url, params)
        for item in dados.get('results', []):
            nome = _escolher_nome(item.get('translations', []))
            if not nome or not item.get('id'):
                continue
            categoria = (item.get('category') or {}).get('name', '')
            exercicios.append({
                'wger_id': item['id'],
                'nome': nome[:120],
                'grupo_muscular': CATEGORIAS_PT.get(categoria, categoria or 'Geral')[:80],
            })
        url, params = dados.get('next'), None
        if not url:
            break
    return exercicios


def importar_exercicios():
    """Cria/atualiza os exercícios do wger no banco. Retorna (criados, atualizados)."""
    criados = atualizados = 0
    for item in buscar_catalogo():
        _, criado = Exercicio.objects.update_or_create(
            wger_id=item['wger_id'],
            defaults={'nome': item['nome'], 'grupo_muscular': item['grupo_muscular']},
        )
        if criado:
            criados += 1
        else:
            atualizados += 1
    return criados, atualizados


def garantir_catalogo():
    """Se ainda não há exercícios do wger no banco, tenta importar. Nunca quebra a tela."""
    if Exercicio.objects.filter(wger_id__isnull=False).exists():
        return
    try:
        importar_exercicios()
    except WgerIndisponivel:
        pass
