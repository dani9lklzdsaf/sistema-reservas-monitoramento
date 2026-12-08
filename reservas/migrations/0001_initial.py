import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Resource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200, verbose_name="Nome")),
                ("description", models.TextField(blank=True, verbose_name="Descrição")),
                (
                    "resource_type",
                    models.CharField(
                        choices=[
                            ("SALA", "Sala"),
                            ("LABORATORIO", "Laboratório"),
                            ("EQUIPAMENTO", "Equipamento"),
                            ("OUTRO", "Outro"),
                        ],
                        default="OUTRO",
                        max_length=20,
                        verbose_name="Tipo",
                    ),
                ),
                ("is_active", models.BooleanField(default=True, verbose_name="Ativo")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Data de cadastro")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Última atualização")),
            ],
            options={
                "verbose_name": "Recurso",
                "verbose_name_plural": "Recursos",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Reservation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "resource",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        to="reservas.resource",
                        verbose_name="Recurso",
                    ),
                ),
                ("responsible_name", models.CharField(max_length=200, verbose_name="Nome do responsável")),
                ("reservation_date", models.DateField(verbose_name="Data da reserva")),
                ("start_time", models.TimeField(verbose_name="Horário inicial")),
                ("end_time", models.TimeField(verbose_name="Horário final")),
                ("notes", models.TextField(blank=True, verbose_name="Observações")),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("ATIVA", "Ativa"),
                            ("CANCELADA", "Cancelada"),
                            ("CONCLUIDA", "Concluída"),
                        ],
                        default="ATIVA",
                        max_length=10,
                        verbose_name="Situação",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Data de criação")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Última atualização")),
            ],
            options={
                "verbose_name": "Reserva",
                "verbose_name_plural": "Reservas",
                "ordering": ["-reservation_date", "-start_time"],
            },
        ),
        migrations.CreateModel(
            name="ReservationHistory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "reservation",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="history",
                        to="reservas.reservation",
                        verbose_name="Reserva",
                    ),
                ),
                (
                    "action",
                    models.CharField(
                        choices=[
                            ("CRIADA", "Criada"),
                            ("CANCELADA", "Cancelada"),
                            ("CONCLUIDA", "Concluída"),
                            ("ATUALIZADA", "Atualizada"),
                        ],
                        max_length=20,
                        verbose_name="Ação",
                    ),
                ),
                ("timestamp", models.DateTimeField(auto_now_add=True, verbose_name="Data/hora")),
                ("notes", models.TextField(blank=True, verbose_name="Notas")),
            ],
            options={
                "verbose_name": "Histórico de Reserva",
                "verbose_name_plural": "Histórico de Reservas",
                "ordering": ["-timestamp"],
            },
        ),
    ]
