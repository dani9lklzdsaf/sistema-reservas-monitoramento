"""
Formulários do Sistema de Reservas.
"""

from django import forms
from .models import Resource, Reservation


class ResourceForm(forms.ModelForm):
    class Meta:
        model = Resource
        fields = ["name", "description", "resource_type", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nome do recurso"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Descrição do recurso"}),
            "resource_type": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
        labels = {
            "name": "Nome",
            "description": "Descrição",
            "resource_type": "Tipo",
            "is_active": "Ativo",
        }


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = [
            "resource",
            "responsible_name",
            "reservation_date",
            "start_time",
            "end_time",
            "notes",
        ]
        widgets = {
            "resource": forms.Select(attrs={"class": "form-select"}),
            "responsible_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Nome do responsável"}
            ),
            "reservation_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "start_time": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "end_time": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Observações (opcional)"}
            ),
        }
        labels = {
            "resource": "Recurso",
            "responsible_name": "Responsável",
            "reservation_date": "Data da Reserva",
            "start_time": "Horário Inicial",
            "end_time": "Horário Final",
            "notes": "Observações",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limita a seleção de recursos apenas aos ativos
        self.fields["resource"].queryset = Resource.objects.filter(is_active=True)

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")
        resource = cleaned_data.get("resource")

        if start_time and end_time:
            if end_time <= start_time:
                self.add_error("end_time", "O horário final deve ser posterior ao horário inicial.")

        if resource and not resource.is_active:
            self.add_error("resource", "Este recurso está inativo e não pode ser reservado.")

        return cleaned_data


class ReservationFilterForm(forms.Form):
    date = forms.DateField(
        required=False,
        label="Data",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    resource = forms.ModelChoiceField(
        queryset=Resource.objects.all(),
        required=False,
        label="Recurso",
        empty_label="Todos os recursos",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = forms.ChoiceField(
        choices=[("", "Todas as situações")] + list(Reservation.Status.choices),
        required=False,
        label="Situação",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
