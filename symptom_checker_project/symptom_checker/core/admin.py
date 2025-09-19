from django.contrib import admin
from .models import Symptom, SymptomCheck, ContactMessage
# Register your models here.
admin.site.register(Symptom)
admin.site.register(SymptomCheck)
admin.site.register(ContactMessage)
