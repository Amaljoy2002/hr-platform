from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import FileResponse
from .models import Application, CandidateProfile, Job
from .serializers import ApplicationSerializer, CandidateProfileSerializer
from candidates.services.resume_parser import parse_resume
from candidates.models import ParsedResume


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def candidate_profile(request):
    user = request.user
    
    if request.method == 'GET':
        try:
            profile = user.candidateprofile
            serializer = CandidateProfileSerializer(profile)
            return Response(serializer.data)
        except CandidateProfile.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    elif request.method == 'POST':
        # Update existing or create new
        try:
            profile = user.candidateprofile
            serializer = CandidateProfileSerializer(profile, data=request.data, partial=True)
        except CandidateProfile.DoesNotExist:
            serializer = CandidateProfileSerializer(data=request.data, context={'request': request})
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_job(request):
    try:
        user = request.user
        job_id = request.data.get('job')
        
        # Check if user has a candidate profile
        try:
            profile = user.candidateprofile
        except CandidateProfile.DoesNotExist:
            return Response(
                {"error": "Please complete your candidate profile before applying."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if job exists
        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            return Response(
                {"error": "Job not found."}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Check for duplicate application
        if Application.objects.filter(candidate=profile, job=job).exists():
            return Response(
                {"error": "You have already applied for this job."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # -------- CREATE APPLICATION --------
        application = Application.objects.create(
            candidate=profile,
            job=job
        )

        # -------- RUN NLP RESUME PARSING --------
        try:
            resume_file_path = application.candidate.resume.path
            parsed_data = parse_resume(resume_file_path)

            ParsedResume.objects.create(
                application=application,
                skills=parsed_data.get("skills"),
                education=parsed_data.get("education"),
                experience=parsed_data.get("experience"),
                raw_text=parsed_data.get("raw_text"),
            )

        except Exception as e:
            # Parsing failure should not stop application
            print("Resume parsing failed:", e)

        serializer = ApplicationSerializer(application)
        return Response(
            {"message": "Application submitted successfully!", "data": serializer.data}, 
            status=status.HTTP_201_CREATED
        )

    except Exception as e:
        return Response(
            {"error": str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_applications(request):
    try:
        user = request.user
        try:
            profile = user.candidateprofile
        except CandidateProfile.DoesNotExist:
             return Response([], status=status.HTTP_200_OK) # No profile = No applications

        applications = Application.objects.filter(candidate=profile).order_by('-applied_at')
        serializer = ApplicationSerializer(applications, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def hr_applications(request):
    """
    Get all applications for jobs posted by the logged-in HR user.
    """
    try:
        user = request.user
        if user.role != 'HR':
             return Response({"error": "Unauthorized access."}, status=status.HTTP_403_FORBIDDEN)

        from django.db.models import Q
        # Fetch jobs by this HR OR orphaned jobs (for testing/legacy support)
        hr_jobs = Job.objects.filter(Q(created_by=user) | Q(created_by__isnull=True))
        
        # Fetch applications for these jobs
        applications = Application.objects.filter(job__in=hr_jobs).order_by('-applied_at')
        
        serializer = ApplicationSerializer(applications, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_application_status(request, application_id):
    """
    Update the status of a specific application.
    """
    try:
        user = request.user
        if user.role != 'HR':
             return Response({"error": "Unauthorized access."}, status=status.HTTP_403_FORBIDDEN)
             
        status_value = request.data.get('status')
        
        try:
            application = Application.objects.get(id=application_id)
        except Application.DoesNotExist:
             return Response({"error": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
             
        # Verify the application belongs to a job posted by this HR
        if application.job.created_by != user:
             return Response({"error": "You are not authorized to updated this application."}, status=status.HTTP_403_FORBIDDEN)
             
        if status_value not in dict(Application.STATUS_CHOICES):
             return Response({"error": "Invalid status value."}, status=status.HTTP_400_BAD_REQUEST)
             
        application.status = status_value
        application.save()
        
        serializer = ApplicationSerializer(application, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_resume(request, application_id):
    """
    Securely download a candidate's resume for HR.
    """
    try:
        user = request.user
        if user.role != 'HR':
            return Response({"error": "Unauthorized access."}, status=status.HTTP_403_FORBIDDEN)

        try:
            application = Application.objects.get(id=application_id)
        except Application.DoesNotExist:
            return Response({"error": "Application not found."}, status=status.HTTP_404_NOT_FOUND)

        # Check permission (HR owns the job)
        if application.job.created_by != user:
            return Response({"error": "You do not have permission to view this resume."}, status=status.HTTP_403_FORBIDDEN)

        resume = application.candidate.resume
        if not resume:
            return Response({"error": "No resume found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            return FileResponse(resume.open(), as_attachment=True, filename=resume.name.split('/')[-1])
        except FileNotFoundError:
             return Response({"error": "Resume file missing from server."}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

