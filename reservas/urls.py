from django.urls import path
from . import views

urlpatterns = [
    # Página inicial
    path("", views.home, name="home"),

    # Recursos
    path("recursos/", views.resource_list, name="resource_list"),
    path("recursos/novo/", views.resource_create, name="resource_create"),
    path("recursos/<int:pk>/", views.resource_detail, name="resource_detail"),
    path("recursos/<int:pk>/editar/", views.resource_edit, name="resource_edit"),
    path("recursos/<int:pk>/toggle/", views.resource_toggle_active, name="resource_toggle_active"),

    # Reservas
    path("reservas/", views.reservation_list, name="reservation_list"),
    path("reservas/nova/", views.reservation_create, name="reservation_create"),
    path("reservas/<int:pk>/", views.reservation_detail, name="reservation_detail"),
    path("reservas/<int:pk>/cancelar/", views.reservation_cancel, name="reservation_cancel"),
    path("reservas/<int:pk>/finalizar/", views.reservation_complete, name="reservation_complete"),

    # Observabilidade
    path("metrics", views.metrics_view, name="metrics"),
    path("health/", views.health_view, name="health"),

    # Demonstração
    path("demo/error/", views.demo_error, name="demo_error"),
    path("demo/slow/", views.demo_slow, name="demo_slow"),
]
