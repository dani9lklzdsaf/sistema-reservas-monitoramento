"""
Views do Sistema de Reservas.
"""

import time
import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from .models import Resource, Reservation, ReservationHistory
from .forms import ResourceForm, ReservationForm, ReservationFilterForm
from .metrics import (
    RESERVAS_CRIADAS,
    RESERVAS_CANCELADAS,
    RESERVAS_CONFLITANTES,
    RESERVAS_CONCLUIDAS,
    APPLICATION_ERRORS,
)

logger = logging.getLogger("reservas")


# ===========================================================================
# Página inicial
# ===========================================================================

def home(request):
    context = {
        "total_resources": Resource.objects.count(),
        "total_reservations": Reservation.objects.count(),
        "active_reservations": Reservation.objects.filter(status=Reservation.Status.ACTIVE).count(),
        "cancelled_reservations": Reservation.objects.filter(status=Reservation.Status.CANCELLED).count(),
        "completed_reservations": Reservation.objects.filter(status=Reservation.Status.COMPLETED).count(),
        "recent_reservations": Reservation.objects.select_related("resource").order_by("-created_at")[:5],
    }
    return render(request, "reservas/home.html", context)


# ===========================================================================
# Recursos
# ===========================================================================

def resource_list(request):
    resources = Resource.objects.all()
    return render(request, "reservas/resource_list.html", {"resources": resources})


def resource_create(request):
    if request.method == "POST":
        form = ResourceForm(request.POST)
        if form.is_valid():
            resource = form.save()
            logger.info("Recurso criado: '%s' (id=%s)", resource.name, resource.pk)
            messages.success(request, f"Recurso '{resource.name}' cadastrado com sucesso.")
            return redirect("resource_list")
    else:
        form = ResourceForm()
    return render(request, "reservas/resource_form.html", {"form": form, "action": "Cadastrar"})


def resource_edit(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    if request.method == "POST":
        form = ResourceForm(request.POST, instance=resource)
        if form.is_valid():
            resource = form.save()
            logger.info("Recurso atualizado: '%s' (id=%s)", resource.name, resource.pk)
            messages.success(request, f"Recurso '{resource.name}' atualizado com sucesso.")
            return redirect("resource_list")
    else:
        form = ResourceForm(instance=resource)
    return render(request, "reservas/resource_form.html", {"form": form, "action": "Editar", "resource": resource})


def resource_detail(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    reservations = Reservation.objects.filter(resource=resource).order_by("-reservation_date", "-start_time")
    return render(request, "reservas/resource_detail.html", {
        "resource": resource,
        "reservations": reservations,
    })


@require_POST
def resource_toggle_active(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    resource.is_active = not resource.is_active
    resource.save()
    status_text = "ativado" if resource.is_active else "desativado"
    logger.info("Recurso %s: '%s' (id=%s)", status_text, resource.name, resource.pk)
    messages.success(request, f"Recurso '{resource.name}' {status_text} com sucesso.")
    return redirect("resource_list")


# ===========================================================================
# Reservas
# ===========================================================================

def reservation_list(request):
    form = ReservationFilterForm(request.GET or None)
    reservations = Reservation.objects.select_related("resource").all()

    if form.is_valid():
        if form.cleaned_data.get("date"):
            reservations = reservations.filter(reservation_date=form.cleaned_data["date"])
        if form.cleaned_data.get("resource"):
            reservations = reservations.filter(resource=form.cleaned_data["resource"])
        if form.cleaned_data.get("status"):
            reservations = reservations.filter(status=form.cleaned_data["status"])

    return render(request, "reservas/reservation_list.html", {
        "reservations": reservations,
        "filter_form": form,
    })


def reservation_create(request):
    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            # Verificação de conflito com lock de banco
            try:
                with transaction.atomic():
                    if reservation.has_conflict():
                        RESERVAS_CONFLITANTES.inc()
                        logger.warning(
                            "Tentativa de reserva conflitante: recurso='%s', data=%s, %s–%s, responsável='%s'",
                            reservation.resource.name,
                            reservation.reservation_date,
                            reservation.start_time,
                            reservation.end_time,
                            reservation.responsible_name,
                        )
                        form.add_error(
                            None,
                            "Já existe uma reserva ativa para este recurso neste horário. "
                            "Escolha outro horário ou recurso.",
                        )
                        return render(request, "reservas/reservation_form.html", {
                            "form": form,
                            "action": "Criar",
                            "conflict_error": True,
                        })

                    reservation.save()
                    ReservationHistory.objects.create(
                        reservation=reservation,
                        action=ReservationHistory.Action.CREATED,
                        notes="Reserva criada pelo usuário.",
                    )
                    RESERVAS_CRIADAS.inc()
                    logger.info(
                        "Reserva criada: id=%s, recurso='%s', responsável='%s', data=%s, %s–%s",
                        reservation.pk,
                        reservation.resource.name,
                        reservation.responsible_name,
                        reservation.reservation_date,
                        reservation.start_time,
                        reservation.end_time,
                    )

            except Exception as exc:
                logger.error("Erro ao criar reserva: %s", exc, exc_info=True)
                APPLICATION_ERRORS.inc()
                messages.error(request, "Ocorreu um erro interno ao criar a reserva.")
                return render(request, "reservas/reservation_form.html", {"form": form, "action": "Criar"})

            messages.success(request, "Reserva criada com sucesso.")
            return redirect("reservation_list")
    else:
        form = ReservationForm()

    return render(request, "reservas/reservation_form.html", {"form": form, "action": "Criar"})


def reservation_detail(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    history = reservation.history.all()
    return render(request, "reservas/reservation_detail.html", {
        "reservation": reservation,
        "history": history,
    })


@require_POST
def reservation_cancel(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    if reservation.status != Reservation.Status.ACTIVE:
        messages.warning(request, "Esta reserva não está ativa e não pode ser cancelada.")
        return redirect("reservation_detail", pk=pk)

    reservation.status = Reservation.Status.CANCELLED
    reservation.save()
    ReservationHistory.objects.create(
        reservation=reservation,
        action=ReservationHistory.Action.CANCELLED,
        notes="Reserva cancelada pelo usuário.",
    )
    RESERVAS_CANCELADAS.inc()
    logger.info(
        "Reserva cancelada: id=%s, recurso='%s', responsável='%s'",
        reservation.pk,
        reservation.resource.name,
        reservation.responsible_name,
    )
    messages.success(request, "Reserva cancelada com sucesso.")
    return redirect("reservation_list")


@require_POST
def reservation_complete(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    if reservation.status != Reservation.Status.ACTIVE:
        messages.warning(request, "Esta reserva não está ativa e não pode ser finalizada.")
        return redirect("reservation_detail", pk=pk)

    reservation.status = Reservation.Status.COMPLETED
    reservation.save()
    ReservationHistory.objects.create(
        reservation=reservation,
        action=ReservationHistory.Action.COMPLETED,
        notes="Reserva finalizada pelo usuário.",
    )
    RESERVAS_CONCLUIDAS.inc()
    logger.info(
        "Reserva finalizada: id=%s, recurso='%s', responsável='%s'",
        reservation.pk,
        reservation.resource.name,
        reservation.responsible_name,
    )
    messages.success(request, "Reserva finalizada com sucesso.")
    return redirect("reservation_list")


# ===========================================================================
# Endpoints de observabilidade
# ===========================================================================

def metrics_view(request):
    """Endpoint /metrics — expõe métricas no formato Prometheus."""
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)


def health_view(request):
    """Endpoint /health/ — verifica disponibilidade da aplicação e do banco."""
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_status = "ok"
    except Exception as exc:
        logger.error("Erro na verificação de saúde do banco: %s", exc)
        db_status = "error"

    status = "ok" if db_status == "ok" else "degraded"
    http_status = 200 if status == "ok" else 503

    return JsonResponse(
        {"status": status, "database": db_status},
        status=http_status,
    )


# ===========================================================================
# Rotas de demonstração
# ===========================================================================

def demo_error(request):
    """
    /demo/error/ — Rota de demonstração de erro.

    Provoca intencionalmente uma exceção para demonstrar:
    - Resposta HTTP 500;
    - Registro do erro nos logs;
    - Incremento da métrica application_errors_total;
    - Visualização no Grafana.

    ATENÇÃO: Desative ou proteja esta rota em produção.
    """
    logger.error(
        "Erro de demonstração disparado em /demo/error/ — simulação de falha intencional para fins acadêmicos."
    )
    APPLICATION_ERRORS.inc()
    raise RuntimeError(
        "[DEMO] Erro intencional disparado em /demo/error/ para fins de demonstração acadêmica."
    )


def demo_slow(request):
    """
    /demo/slow/ — Rota de demonstração de lentidão.

    Aguarda 3 segundos antes de responder para demonstrar:
    - Impacto da latência na métrica http_request_duration_seconds;
    - Visualização do aumento de tempo de resposta no Grafana.

    ATENÇÃO: Desative ou proteja esta rota em produção.
    """
    logger.info("Operação lenta iniciada em /demo/slow/ — aguardando 3 segundos.")
    time.sleep(3)
    logger.info("Operação lenta concluída em /demo/slow/.")
    return render(request, "reservas/demo_slow.html")
