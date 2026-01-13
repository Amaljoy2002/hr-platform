from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import UserSerializer
from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import serializers

User = get_user_model()

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({
            'message': 'User registered successfully',
            'user_id': user.id
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make the username field optional, as we will use 'identifier'
        self.fields[self.username_field].required = False

    def validate(self, attrs):
        # Retrieve 'identifier' from the raw request data
        identifier = self.initial_data.get('identifier')
        password = attrs.get('password')

        if not identifier:
            raise serializers.ValidationError({"identifier": "This field is required."})

        if not password:
             raise serializers.ValidationError({"password": "This field is required."})

        # Try to match the user by username OR email
        user = User.objects.filter(Q(username=identifier) | Q(email=identifier)).first()

        if user:
            # If user exists, force the serializer to use the correct username for authentication
            attrs[self.username_field] = user.get_username()
        else:
            # If no user found, we can let super().validate fail or raise immediately
            raise serializers.ValidationError({"detail": "No active account found with the given credentials"})

        # Call the parent validation which performs the actual authentication
        try:
            data = super().validate(attrs)
        except Exception:
            raise serializers.ValidationError({"detail": "Invalid credentials provided."})

        # Custom response data
        data['role'] = self.user.role
        data['user_id'] = self.user.id
        data['username'] = self.user.username
        
        return data

class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_hr_user(request):
    # Only Allow Admin
    if request.user.role != 'ADMIN':
        return Response({'error': 'Permission denied. Only Admins can create HR users.'}, status=status.HTTP_403_FORBIDDEN)
    
    data = request.data.copy()
    data['role'] = 'HR'  # Force role to be HR
    
    serializer = UserSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({
            'message': 'HR User created successfully',
            'user_id': user.id,
            'username': user.username
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
