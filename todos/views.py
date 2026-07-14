from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.shortcuts import redirect
from .models import Todo, UserProfile
from .serializers import TodoSerializer, UserSerializer, UserRegistrationSerializer
from .email_utils import send_email


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            # Create user profile with verification token
            profile = UserProfile.objects.create(user=user)

            # Send verification email with link
            verification_link = f"http://localhost:8000/api/users/verify/?token={profile.verification_token}"
            send_email(
                to_email=user.email,
                subject="Verify Your Todo App Account",
                content=f"""
                    <p>Hi {user.username},</p>
                    <p>Thanks for signing up! Please verify your account by clicking the link below:</p>
                    <a href="{verification_link}" style="padding: 10px 20px; background: #667eea; color: white; text-decoration: none; border-radius: 5px;">
                        Verify My Account
                    </a>
                    <p>Or copy this link: {verification_link}</p>
                    <p>This link will remain active as long as your account exists.</p>
                """
            )

            return Response({
                'message': 'Registration successful! Please check your email to verify your account.',
                'user': UserSerializer(user).data,
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def verify(self, request):
        token = request.query_params.get('token')
        if not token:
            return Response({'error': 'Token is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            profile = UserProfile.objects.get(verification_token=token)
            profile.is_verified = True
            profile.save()
            return redirect('http://localhost:5173/login?verified=true')
        except UserProfile.DoesNotExist:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        username = request.data.get('username')
        password = request.data.get('password')

        user = authenticate(username=username, password=password)
        if user is not None:
            try:
                profile = UserProfile.objects.get(user=user)
                if not profile.is_verified:
                    return Response({
                        'error': 'Please verify your email before logging in.'
                    }, status=status.HTTP_401_UNAUTHORIZED)
            except UserProfile.DoesNotExist:
                pass

            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'user': UserSerializer(user).data,
                'token': token.key
            }, status=status.HTTP_200_OK)
        return Response({
            'error': 'Invalid credentials'
        }, status=status.HTTP_401_UNAUTHORIZED)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def current(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class TodoViewSet(viewsets.ModelViewSet):
    serializer_class = TodoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Todo.objects.filter(user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)