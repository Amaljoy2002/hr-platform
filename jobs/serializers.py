from rest_framework import serializers
from .models import Job

class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ['id', 'title', 'company_name', 'location', 'job_type', 'description', 'benefits', 'salary_range', 'created_by', 'created_at']
        read_only_fields = ['id', 'created_by', 'created_at']
