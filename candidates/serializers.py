from rest_framework import serializers
from .models import Application, CandidateProfile
from candidates.models import ParsedResume


class CandidateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateProfile
        fields = '__all__'
        read_only_fields = ['user', 'created_at']

    def create(self, validated_data):
        user = self.context['request'].user
        # Ensure user doesn't already have a profile
        if CandidateProfile.objects.filter(user=user).exists():
             raise serializers.ValidationError("Profile already exists")
        
        return CandidateProfile.objects.create(user=user, **validated_data)

class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.ReadOnlyField(source='job.title')
    job_location = serializers.ReadOnlyField(source='job.location')
    job_type = serializers.ReadOnlyField(source='job.job_type')
    parsed_resume = serializers.SerializerMethodField()
    
    # Candidate details for HR view
    candidate_name = serializers.SerializerMethodField()
    candidate_email = serializers.ReadOnlyField(source='candidate.email')
    candidate_id = serializers.ReadOnlyField(source='candidate.id')
    resume_url = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = ['id', 'candidate', 'candidate_name', 'candidate_email', 'candidate_id', 'resume_url', 'job', 'status', 'applied_at', 'job_title', 'job_location', 'job_type','parsed_resume']
        read_only_fields = ['id', 'candidate', 'status', 'applied_at']

    def get_candidate_name(self, obj):
        return f"{obj.candidate.first_name} {obj.candidate.last_name}"

    def get_resume_url(self, obj):
        resume = obj.candidate.resume
        if resume and resume.name:
            try:
                # Check if file exists in storage
                if resume.storage.exists(resume.name):
                     request = self.context.get('request')
                     if request:
                         return request.build_absolute_uri(resume.url)
                     return resume.url
            except Exception:
                pass
        return None

    def get_parsed_resume(self, obj):
        try:
            parsed = obj.parsed_resume   # from OneToOneField related_name
            return {
                "skills": parsed.skills,
                "education": parsed.education,
                "experience": parsed.experience,
            }
        except ParsedResume.DoesNotExist:
            return None

    def create(self, validated_data):
        # Automatically assign candidate from the user profile
        user = self.context['request'].user
        
        # Check if user has a profile
        try:
            profile = user.candidateprofile
        except CandidateProfile.DoesNotExist:
            raise serializers.ValidationError("User does not have a candidate profile.")

        validated_data['candidate'] = profile
        return super().create(validated_data)
