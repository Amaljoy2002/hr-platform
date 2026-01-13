from django.urls import path
from .views import job_list, hr_job_list, create_job, job_detail, update_job, delete_job

urlpatterns = [
    path('jobs/', job_list, name='job_list'),
    path('hr/jobs/', hr_job_list, name='hr_job_list'),
    path('jobs/create/', create_job, name='create_job'),
    path('jobs/<int:pk>/', job_detail, name='job_detail'),
    path('jobs/<int:pk>/update/', update_job, name='update_job'),
    path('jobs/<int:pk>/delete/', delete_job, name='delete_job'),
]
