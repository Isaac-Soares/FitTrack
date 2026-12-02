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