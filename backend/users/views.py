from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import RegistrationForm


class RegistrationView(CreateView):
    form_class = RegistrationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Konto zostało utworzone. Możesz się zalogować.")
        return response
