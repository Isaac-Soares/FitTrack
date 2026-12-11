from django.core.management.base import BaseCommand, CommandError

from treinos.wger import WgerIndisponivel, importar_exercicios


class Command(BaseCommand):
    help = 'Importa o catálogo de exercícios da API do wger para o banco.'

    def handle(self, *args, **options):
        try:
            criados, atualizados = importar_exercicios()
        except WgerIndisponivel as erro:
            raise CommandError(str(erro))
        self.stdout.write(self.style.SUCCESS(
            f'Importação concluída: {criados} novos, {atualizados} atualizados.'
        ))
