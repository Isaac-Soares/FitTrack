from datetime import date
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from accounts.models import Perfil
from .models import EvolucaoCarga, Exercicio, RotinaExercicio, RotinaTreino
from .services import calcular_evolucao_exercicio, calcular_imc, calcular_progresso_usuario


class TreinosBackendTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(username='tales', password='senha123')
        self.outro_usuario = User.objects.create_user(username='outro', password='senha123')
        self.perfil = Perfil.objects.create(
            usuario=self.usuario,
            peso=75.0,
            altura=1.78,
            objetivo='Hipertrofia',
        )
        self.exercicio = Exercicio.objects.create(
            nome='Supino Reto',
            grupo_muscular='Peito',
            wger_id=73,
        )
        self.rotina = RotinaTreino.objects.create(
            usuario=self.usuario,
            nome='Treino A',
            dia_semana='Segunda',
        )
        self.item = RotinaExercicio.objects.create(
            rotina=self.rotina,
            exercicio=self.exercicio,
            series=4,
            repeticoes=10,
        )
        EvolucaoCarga.objects.create(
            usuario=self.usuario,
            exercicio=self.exercicio,
            data=date(2026, 11, 1),
            carga_kg=40.0,
        )
        EvolucaoCarga.objects.create(
            usuario=self.usuario,
            exercicio=self.exercicio,
            data=date(2026, 11, 15),
            carga_kg=50.0,
        )

    def test_calculo_imc(self):
        self.assertEqual(calcular_imc(self.perfil), 23.67)

    def test_calculo_evolucao_exercicio(self):
        evolucao = calcular_evolucao_exercicio(self.usuario, self.exercicio)
        self.assertEqual(evolucao['total_registros'], 2)
        self.assertEqual(evolucao['carga_inicial'], 40.0)
        self.assertEqual(evolucao['carga_atual'], 50.0)
        self.assertEqual(evolucao['carga_maxima'], 50.0)
        self.assertEqual(evolucao['variacao_kg'], 10.0)
        self.assertEqual(evolucao['variacao_percentual'], 25.0)

    def test_calculo_progresso_usuario(self):
        resumo = calcular_progresso_usuario(self.usuario)
        self.assertEqual(resumo['total_rotinas'], 1)
        self.assertEqual(resumo['total_exercicios_planejados'], 1)
        self.assertEqual(resumo['total_registros_carga'], 2)
        self.assertEqual(resumo['progresso_medio_percentual'], 25.0)
        self.assertEqual(resumo['imc'], 23.67)

    def test_rota_protegida_redireciona_para_login(self):
        response = self.client.get(reverse('treinos:lista'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_criar_rotina_autenticado(self):
        self.client.login(username='tales', password='senha123')
        response = self.client.post(
            reverse('treinos:criar'),
            {'nome': 'Treino B', 'dia_semana': 'Quarta'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(RotinaTreino.objects.filter(usuario=self.usuario, nome='Treino B').exists())

    def test_isolamento_entre_usuarios(self):
        self.client.login(username='outro', password='senha123')
        response = self.client.post(
            reverse('treinos:editar', args=[self.rotina.id]),
            {'nome': 'Invadido', 'dia_semana': 'Sexta'},
        )
        self.assertEqual(response.status_code, 404)

    def test_endpoint_json_rotinas(self):
        self.client.login(username='tales', password='senha123')
        response = self.client.get(reverse('treinos:rotinas_json'))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['usuario'], 'tales')
        self.assertEqual(len(payload['rotinas']), 1)
        self.assertEqual(payload['rotinas'][0]['exercicios'][0]['nome'], 'Supino Reto')

class WgerImportacaoTests(TestCase):
    RESPOSTA = {
        'next': None,
        'results': [
            {'id': 73, 'category': {'id': 11, 'name': 'Chest'},
             'translations': [{'language': 2, 'name': 'Bench Press'}]},
            {'id': 74, 'category': {'id': 9, 'name': 'Legs'},
             'translations': [{'language': 2, 'name': 'Squat'}, {'language': 7, 'name': 'Agachamento'}]},
            {'id': 75, 'category': {'id': 9, 'name': 'Legs'}, 'translations': []},
        ],
    }

    def _falso(self, dados):
        from unittest import mock
        r = mock.Mock()
        r.raise_for_status.return_value = None
        r.json.return_value = dados
        return mock.patch('treinos.wger.requests.get', return_value=r)

    def test_importa_exercicios(self):
        from .wger import importar_exercicios
        with self._falso(self.RESPOSTA):
            criados, atualizados = importar_exercicios()
            self.assertEqual((criados, atualizados), (2, 0))
            self.assertEqual(importar_exercicios(), (0, 2))  # sem duplicar
        self.assertEqual(Exercicio.objects.get(wger_id=74).nome, 'Agachamento')
        self.assertEqual(Exercicio.objects.get(wger_id=73).grupo_muscular, 'Peito')

    def test_api_fora_do_ar_nao_quebra_tela(self):
        from unittest import mock
        import requests
        usuario = User.objects.create_user(username='w', password='x')
        rotina = RotinaTreino.objects.create(usuario=usuario, nome='A', dia_semana='Segunda')
        self.client.login(username='w', password='x')
        with mock.patch('treinos.wger.requests.get', side_effect=requests.Timeout):
            r = self.client.get(reverse('treinos:adicionar_exercicio', args=[rotina.id]))
        self.assertEqual(r.status_code, 200)

    def test_tela_importa_catalogo_vazio(self):
        usuario = User.objects.create_user(username='w2', password='x')
        rotina = RotinaTreino.objects.create(usuario=usuario, nome='A', dia_semana='Segunda')
        self.client.login(username='w2', password='x')
        with self._falso(self.RESPOSTA):
            r = self.client.get(reverse('treinos:adicionar_exercicio', args=[rotina.id]))
        self.assertContains(r, 'Agachamento')
