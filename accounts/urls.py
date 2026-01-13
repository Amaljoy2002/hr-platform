from django.urls import path
from .views import register_user, MyTokenObtainPairView, create_hr_user
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('register/', register_user, name='register'),
    path('login/', MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('admin/create-hr/', create_hr_user, name='create_hr'),
]
