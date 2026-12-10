from django.contrib.auth.models import User
from django.db import models


class Exercicio(models.Model):
    wger_id = models.IntegerField(null=True, blank=True, unique=True)
    nome = models.CharField(max_length=120)
    grupo_muscular = models.CharField(max_length=80)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} ({self.grupo_muscular})'


class RotinaTreino(models.Model):
    DIAS_SEMANA = [
        ('Segunda', 'Segunda-feira'),
        ('Terça', 'Terça-feira'),
        ('Quarta', 'Quarta-feira'),
        ('Quinta', 'Quinta-feira'),
        ('Sexta', 'Sexta-feira'),
        ('Sábado', 'Sábado'),
        ('Domingo', 'Domingo'),
    ]

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='rotinas',
    )
    nome = models.CharField(max_length=120)
    dia_semana = models.CharField(max_length=20, choices=DIAS_SEMANA)
    exercicios = models.ManyToManyField(
        Exercicio,
        through='RotinaExercicio',
        related_name='rotinas',
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.nome} - {self.dia_semana}'


class RotinaExercicio(models.Model):
    rotina = models.ForeignKey(
        RotinaTreino,
        on_delete=models.CASCADE,
        related_name='itens',
    )
    exercicio = models.ForeignKey(
        Exercicio,
        on_delete=models.CASCADE,
        related_name='rotinas_exercicio',
    )
    series = models.PositiveIntegerField()
    repeticoes = models.PositiveIntegerField()

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.exercicio.nome} ({self.series}x{self.repeticoes})'


class EvolucaoCarga(models.Model):
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='evolucoes_carga',
    )
    exercicio = models.ForeignKey(
        Exercicio,
        on_delete=models.CASCADE,
        related_name='evolucoes_carga',
    )
    data = models.DateField()
    carga_kg = models.FloatField()

    class Meta:
        ordering = ['data', 'id']

    def __str__(self):
        return f'{self.exercicio.nome} - {self.carga_kg}kg ({self.data})'