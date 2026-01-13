from django.urls import path
from .views import apply_job, candidate_profile, my_applications, hr_applications, update_application_status, download_resume

urlpatterns = [
    path('profile/', candidate_profile, name='candidate_profile'),
    path('apply/', apply_job, name='apply_job'),
    path('my/', my_applications, name='my_applications'),
    
    # HR Endpoints
    path('hr/all/', hr_applications, name='hr_applications'),
    path('hr/update/<int:application_id>/', update_application_status, name='update_application_status'),
    path('hr/download/<int:application_id>/', download_resume, name='download_resume'),
]
