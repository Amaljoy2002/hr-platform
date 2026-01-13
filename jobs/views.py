from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework import status
from .models import Job
from .serializers import JobSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticatedOrReadOnly])
def job_list(request):
    """
    List all jobs.
    Publicly accessible (Read-only).
    """
    jobs = Job.objects.all().order_by('-created_at')
    serializer = JobSerializer(jobs, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def hr_job_list(request):
    """
    List jobs created by the logged-in HR OR orphaned jobs.
    """
    if request.user.role != 'HR':
        return Response({'error': 'Permission denied. HR access only.'}, status=status.HTTP_403_FORBIDDEN)
    
    from django.db.models import Q
    jobs = Job.objects.filter(Q(created_by=request.user) | Q(created_by__isnull=True)).order_by('-created_at')
    serializer = JobSerializer(jobs, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_job(request):
    """
    Create a new job.
    Automatically sets the creator to the logged-in HR.
    Now supports saving 'company_name' from request data.
    """
    if request.user.role != 'HR':
        return Response({'error': 'Permission denied. Only HR users can create jobs.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = JobSerializer(data=request.data)
    if serializer.is_valid():
        company_name = request.data.get('company_name', '')
        job = serializer.save(created_by=request.user, company_name=company_name)
        return Response({
            'message': 'Job created successfully',
            'job': JobSerializer(job).data
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_job(request, pk):
    """
    Update a job.
    HR can only update their own jobs or claim orphaned ones.
    Now supports updating 'company_name'.
    """
    if request.user.role != 'HR':
        return Response({'error': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        job = Job.objects.get(pk=pk)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    # Ownership check (Allow if owned by user OR if it's an orphaned job)
    if job.created_by is not None and job.created_by != request.user:
        return Response({'error': 'You do not have permission to edit this job.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = JobSerializer(job, data=request.data, partial=True)
    if serializer.is_valid():
        # Claim ownership on edit and update company_name if provided
        save_kwargs = {'created_by': request.user}
        if 'company_name' in request.data:
             save_kwargs['company_name'] = request.data['company_name']

        serializer.save(**save_kwargs)
        return Response({'message': 'Job updated successfully', 'job': serializer.data})
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_job(request, pk):
    """
    Delete a job.
    HR can only delete their own jobs.
    """
    if request.user.role != 'HR':
        return Response({'error': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        job = Job.objects.get(pk=pk)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    # Ownership check
    if job.created_by is not None and job.created_by != request.user:
        return Response({'error': 'You do not have permission to delete this job.'}, status=status.HTTP_403_FORBIDDEN)

    job.delete()
    return Response({'message': 'Job deleted successfully'}, status=status.HTTP_204_NO_CONTENT)

@api_view(['GET'])
@permission_classes([IsAuthenticatedOrReadOnly])
def job_detail(request, pk):
    """
    Retrieve details of a single job.
    """
    try:
        job = Job.objects.get(pk=pk)
    except Job.DoesNotExist:
        return Response({'message': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    serializer = JobSerializer(job)
    return Response(serializer.data)
