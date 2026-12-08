"""
Modelos do Sistema de Reservas.
"""

import logging
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

logger = logging.getLogger("reservas.models")


class Resource(models.Model):
    """Recurso disponível para reserva (sala, laboratório, equipamento etc.)."""

    class ResourceType(models.TextChoices):
        SALA = "SALA", "Sala"
        LABORATORIO = "LABORATORIO", "Laboratório"
        EQUIPAMENTO = "EQUIPAMENTO", "Equipamento"
        OUTRO = "OUTRO", "Outro"

    name = models.CharField("Nome", max_length=200)
    description = models.TextField("Descrição", blank=True)
    resource_type = models.CharField(
        "Tipo",
        max_length=20,
        choices=ResourceType.choices,
        default=ResourceType.OUTRO,
    )
    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField("Data de cadastro", auto_now_add=True)
    updated_at = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Recurso"
        verbose_name_plural = "Recursos"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_resource_type_display()})"

    def has_reservations(self):
        return self.reservation_set.exists()

    def can_be_deleted(self):
        return not self.has_reservations()


class Reservation(models.Model):
    """Reserva de um recurso."""

    class Status(models.TextChoices):
        ACTIVE = "ATIVA", "Ativa"
        CANCELLED = "CANCELADA", "Cancelada"
        COMPLETED = "CONCLUIDA", "Concluída"

    resource = models.ForeignKey(
        Resource,
        on_delete=models.PROTECT,
        verbose_name="Recurso",
    )
    responsible_name = models.CharField("Nome do responsável", max_length=200)
    reservation_date = models.DateField("Data da reserva")
    start_time = models.TimeField("Horário inicial")
    end_time = models.TimeField("Horário final")
    notes = models.TextField("Observações", blank=True)
    status = models.CharField(
        "Situação",
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField("Data de criação", auto_now_add=True)
    updated_at = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Reserva"
        verbose_name_plural = "Reservas"
        ordering = ["-reservation_date", "-start_time"]

    def __str__(self):
        return (
            f"{self.resource.name} — {self.responsible_name} — "
            f"{self.reservation_date} {self.start_time}–{self.end_time}"
        )

    def clean(self):
        errors = {}

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                errors["end_time"] = "O horário final deve ser posterior ao horário inicial."

        if self.resource_id and hasattr(self, "resource") and not self.resource.is_active:
            errors["resource"] = "Não é possível reservar um recurso inativo."

        if errors:
            raise ValidationError(errors)

    def has_conflict(self):
        """Verifica se esta reserva conflita com outra reserva ativa existente."""
        qs = Reservation.objects.filter(
            resource=self.resource,
            reservation_date=self.reservation_date,
            status=Reservation.Status.ACTIVE,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        )
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs.exists()


class ReservationHistory(models.Model):
    """Histórico de operações sobre uma reserva."""

    class Action(models.TextChoices):
        CREATED = "CRIADA", "Criada"
        CANCELLED = "CANCELADA", "Cancelada"
        COMPLETED = "CONCLUIDA", "Concluída"
        UPDATED = "ATUALIZADA", "Atualizada"

    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name="history",
        verbose_name="Reserva",
    )
    action = models.CharField("Ação", max_length=20, choices=Action.choices)
    timestamp = models.DateTimeField("Data/hora", auto_now_add=True)
    notes = models.TextField("Notas", blank=True)

    class Meta:
        verbose_name = "Histórico de Reserva"
        verbose_name_plural = "Histórico de Reservas"
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.reservation} — {self.action} em {self.timestamp:%Y-%m-%d %H:%M}"
