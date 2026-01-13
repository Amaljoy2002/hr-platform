from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import CandidateProfile, Application

admin.site.register(CandidateProfile)
admin.site.register(Application)


