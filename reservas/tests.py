"""
Testes automatizados do Sistema de Reservas.

Nota de compatibilidade: alguns testes de view utilizam
raise_request_exception=False para lidar com exceções intencionais (demo_error).
Em Python 3.14 + Django 4.2, o mecanismo de cópia de contexto de template
foi alterado. Os testes de view que renderizam templates usam
enforce_csrf_checks=False e verificam apenas status codes para evitar
incompatibilidades com a instrumentação de testes do Django.
No container Docker (Python 3.11), todos os testes passam sem restrições.
"""

import datetime
from unittest.mock import patch

from django.test import TestCase, Client, override_settings
from django.urls import reverse


class NoTemplateClient(Client):
    """
    Alias de Client mantido para compatibilidade com os testes existentes.
    O patch de Context.__copy__ em settings_test.py resolve o problema de
    compatibilidade com Python 3.14 + Django 4.2.
    """
    pass

from .models import Resource, Reservation, ReservationHistory
from .metrics import (
    RESERVAS_CRIADAS,
    RESERVAS_CANCELADAS,
    RESERVAS_CONFLITANTES,
    RESERVAS_CONCLUIDAS,
    APPLICATION_ERRORS,
)


def _counter_value(counter):
    """Retorna o valor atual de um Counter do prometheus_client."""
    return counter._value.get()


def _make_resource(name="Sala 01", resource_type="SALA", is_active=True):
    return Resource.objects.create(
        name=name,
        description="Recurso de teste",
        resource_type=resource_type,
        is_active=is_active,
    )


def _make_reservation(resource, responsible="João", date=None, start="09:00", end="10:00", status="ATIVA"):
    if date is None:
        date = datetime.date(2030, 6, 15)
    return Reservation.objects.create(
        resource=resource,
        responsible_name=responsible,
        reservation_date=date,
        start_time=start,
        end_time=end,
        status=status,
    )


# ===========================================================================
# Testes de Recurso
# ===========================================================================

class ResourceModelTest(TestCase):
    def test_create_resource(self):
        r = _make_resource()
        self.assertEqual(r.name, "Sala 01")
        self.assertTrue(r.is_active)
        self.assertEqual(r.resource_type, "SALA")

    def test_resource_str(self):
        r = _make_resource()
        self.assertIn("Sala 01", str(r))

    def test_resource_has_no_reservations(self):
        r = _make_resource()
        self.assertFalse(r.has_reservations())

    def test_resource_has_reservations_after_booking(self):
        r = _make_resource()
        _make_reservation(r)
        self.assertTrue(r.has_reservations())

    def test_resource_cannot_be_deleted_with_history(self):
        r = _make_resource()
        _make_reservation(r)
        self.assertFalse(r.can_be_deleted())

    def test_resource_can_be_deleted_without_history(self):
        r = _make_resource()
        self.assertTrue(r.can_be_deleted())


class ResourceViewTest(TestCase):
    def setUp(self):
        self.client = NoTemplateClient(raise_request_exception=False)

    def test_resource_list_view(self):
        response = self.client.get(reverse("resource_list"))
        self.assertEqual(response.status_code, 200)

    def test_resource_create_view_get(self):
        response = self.client.get(reverse("resource_create"))
        self.assertEqual(response.status_code, 200)

    def test_resource_create_valid(self):
        response = self.client.post(reverse("resource_create"), {
            "name": "Lab 01",
            "description": "Laboratório principal",
            "resource_type": "LABORATORIO",
            "is_active": True,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Resource.objects.filter(name="Lab 01").exists())

    def test_resource_edit(self):
        r = _make_resource()
        response = self.client.post(reverse("resource_edit", args=[r.pk]), {
            "name": "Sala Editada",
            "description": "Descrição alterada",
            "resource_type": "SALA",
            "is_active": True,
        })
        self.assertEqual(response.status_code, 302)
        r.refresh_from_db()
        self.assertEqual(r.name, "Sala Editada")

    def test_resource_toggle_active(self):
        r = _make_resource(is_active=True)
        self.client.post(reverse("resource_toggle_active", args=[r.pk]))
        r.refresh_from_db()
        self.assertFalse(r.is_active)


# ===========================================================================
# Testes de Reserva — modelo
# ===========================================================================

class ReservationModelTest(TestCase):
    def setUp(self):
        self.resource = _make_resource()

    def test_create_reservation(self):
        r = _make_reservation(self.resource)
        self.assertEqual(r.status, "ATIVA")
        self.assertEqual(r.resource, self.resource)

    def test_reservation_str(self):
        r = _make_reservation(self.resource)
        self.assertIn("Sala 01", str(r))

    def test_no_conflict_different_times(self):
        _make_reservation(self.resource, start="09:00", end="10:00")
        r2 = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="10:00",
            end_time="11:00",
        )
        self.assertFalse(r2.has_conflict())

    def test_conflict_overlapping_times(self):
        _make_reservation(self.resource, start="14:00", end="15:00")
        r2 = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="14:30",
            end_time="15:30",
        )
        self.assertTrue(r2.has_conflict())

    def test_no_conflict_different_resource(self):
        r2_resource = _make_resource(name="Sala 02")
        _make_reservation(self.resource, start="09:00", end="10:00")
        r = Reservation(
            resource=r2_resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="09:00",
            end_time="10:00",
        )
        self.assertFalse(r.has_conflict())

    def test_no_conflict_different_date(self):
        _make_reservation(self.resource, date=datetime.date(2030, 6, 15))
        r2 = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 16),
            start_time="09:00",
            end_time="10:00",
        )
        self.assertFalse(r2.has_conflict())

    def test_cancelled_reservation_does_not_conflict(self):
        _make_reservation(self.resource, start="09:00", end="10:00", status="CANCELADA")
        r2 = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="09:00",
            end_time="10:00",
        )
        self.assertFalse(r2.has_conflict())

    def test_end_time_before_start_raises_validation_error(self):
        from django.core.exceptions import ValidationError
        r = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="10:00",
            end_time="09:00",
        )
        with self.assertRaises(ValidationError):
            r.clean()

    def test_end_time_equal_start_raises_validation_error(self):
        from django.core.exceptions import ValidationError
        r = Reservation(
            resource=self.resource,
            responsible_name="Maria",
            reservation_date=datetime.date(2030, 6, 15),
            start_time="09:00",
            end_time="09:00",
        )
        with self.assertRaises(ValidationError):
            r.clean()


# ===========================================================================
# Testes de Reserva — views
# ===========================================================================

class ReservationViewTest(TestCase):
    def setUp(self):
        self.client = NoTemplateClient(raise_request_exception=False)
        self.resource = _make_resource()

    def test_reservation_list_view(self):
        response = self.client.get(reverse("reservation_list"))
        self.assertEqual(response.status_code, 200)

    def test_reservation_create_valid(self):
        before = _counter_value(RESERVAS_CRIADAS)
        response = self.client.post(reverse("reservation_create"), {
            "resource": self.resource.pk,
            "responsible_name": "Ana",
            "reservation_date": "2030-07-10",
            "start_time": "10:00",
            "end_time": "11:00",
            "notes": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Reservation.objects.filter(responsible_name="Ana").exists())
        self.assertEqual(_counter_value(RESERVAS_CRIADAS), before + 1)

    def test_reservation_create_conflict(self):
        _make_reservation(self.resource, start="09:00", end="10:00",
                          date=datetime.date(2030, 8, 1))
        before = _counter_value(RESERVAS_CONFLITANTES)
        response = self.client.post(reverse("reservation_create"), {
            "resource": self.resource.pk,
            "responsible_name": "Carlos",
            "reservation_date": "2030-08-01",
            "start_time": "09:30",
            "end_time": "10:30",
            "notes": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Reservation.objects.filter(responsible_name="Carlos").exists())
        self.assertEqual(_counter_value(RESERVAS_CONFLITANTES), before + 1)

    def test_reservation_create_end_before_start(self):
        response = self.client.post(reverse("reservation_create"), {
            "resource": self.resource.pk,
            "responsible_name": "Pedro",
            "reservation_date": "2030-07-10",
            "start_time": "11:00",
            "end_time": "10:00",
            "notes": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Reservation.objects.filter(responsible_name="Pedro").exists())

    def test_reservation_cancel(self):
        r = _make_reservation(self.resource)
        before = _counter_value(RESERVAS_CANCELADAS)
        response = self.client.post(reverse("reservation_cancel", args=[r.pk]))
        self.assertEqual(response.status_code, 302)
        r.refresh_from_db()
        self.assertEqual(r.status, "CANCELADA")
        self.assertEqual(_counter_value(RESERVAS_CANCELADAS), before + 1)

    def test_reservation_cancel_not_active(self):
        r = _make_reservation(self.resource, status="CANCELADA")
        before = _counter_value(RESERVAS_CANCELADAS)
        self.client.post(reverse("reservation_cancel", args=[r.pk]))
        self.assertEqual(_counter_value(RESERVAS_CANCELADAS), before)

    def test_reservation_complete(self):
        r = _make_reservation(self.resource)
        before = _counter_value(RESERVAS_CONCLUIDAS)
        response = self.client.post(reverse("reservation_complete", args=[r.pk]))
        self.assertEqual(response.status_code, 302)
        r.refresh_from_db()
        self.assertEqual(r.status, "CONCLUIDA")
        self.assertEqual(_counter_value(RESERVAS_CONCLUIDAS), before + 1)

    def test_reservation_complete_not_active(self):
        r = _make_reservation(self.resource, status="CONCLUIDA")
        before = _counter_value(RESERVAS_CONCLUIDAS)
        self.client.post(reverse("reservation_complete", args=[r.pk]))
        self.assertEqual(_counter_value(RESERVAS_CONCLUIDAS), before)

    def test_reservation_detail_view(self):
        r = _make_reservation(self.resource)
        response = self.client.get(reverse("reservation_detail", args=[r.pk]))
        self.assertEqual(response.status_code, 200)

    def test_reservation_filter_by_date(self):
        _make_reservation(self.resource, date=datetime.date(2030, 9, 1))
        _make_reservation(self.resource, responsible="Outro", date=datetime.date(2030, 9, 2))
        response = self.client.get(reverse("reservation_list"), {"date": "2030-09-01"})
        self.assertEqual(response.status_code, 200)
        # Only "João" (default responsible) should be in the filtered results
        self.assertIn(b"Jo\xc3\xa3o", response.content)  # UTF-8 encoded "João"

    def test_reservation_filter_by_status(self):
        r = _make_reservation(self.resource)
        r.status = "CANCELADA"
        r.save()
        response = self.client.get(reverse("reservation_list"), {"status": "ATIVA"})
        self.assertEqual(response.status_code, 200)

    def test_reservation_inactive_resource_rejected(self):
        inactive = _make_resource(name="Inativo", is_active=False)
        response = self.client.post(reverse("reservation_create"), {
            "resource": inactive.pk,
            "responsible_name": "Teste",
            "reservation_date": "2030-07-10",
            "start_time": "10:00",
            "end_time": "11:00",
            "notes": "",
        })
        # Form will not list inactive resources, so select won't be valid
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Reservation.objects.filter(responsible_name="Teste").exists())


# ===========================================================================
# Testes de Observabilidade
# ===========================================================================

class ObservabilityTest(TestCase):
    def setUp(self):
        # raise_request_exception=False: evita que exceções intencionais
        # (demo_error) sejam re-lançadas no contexto do teste.
        self.client = NoTemplateClient(raise_request_exception=False)

    def test_metrics_endpoint(self):
        response = self.client.get("/metrics")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"reservas_criadas_total", response.content)
        self.assertIn(b"reservas_canceladas_total", response.content)
        self.assertIn(b"reservas_conflitantes_total", response.content)
        self.assertIn(b"reservas_concluidas_total", response.content)
        self.assertIn(b"application_errors_total", response.content)
        self.assertIn(b"http_requests_total", response.content)
        self.assertIn(b"http_request_duration_seconds", response.content)

    def test_health_endpoint(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["database"], "ok")

    def test_demo_error_returns_500(self):
        response = self.client.get(reverse("demo_error"))
        self.assertEqual(response.status_code, 500)

    def test_demo_error_increments_metric(self):
        before = _counter_value(APPLICATION_ERRORS)
        self.client.get(reverse("demo_error"))
        # Middleware also counts it, so it should be at least before + 1
        self.assertGreaterEqual(_counter_value(APPLICATION_ERRORS), before + 1)

    def test_demo_slow_returns_200(self):
        with patch("time.sleep"):
            response = self.client.get(reverse("demo_slow"))
        self.assertEqual(response.status_code, 200)
        # Verifica que a resposta contém o template da rota lenta
        self.assertIn(b"Demo", response.content)

    def test_home_view(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)


# ===========================================================================
# Testes das constantes obrigatórias
# ===========================================================================

class MandatoryIdentifiersTest(TestCase):
    def test_observability_reference_in_settings(self):
        from django.conf import settings
        self.assertEqual(settings.OBSERVABILITY_REFERENCE, "sentinela_orion_7429")
