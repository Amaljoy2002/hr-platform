from django.db import models

# Create your models here.
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class CandidateProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    # Basic Info
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()

    # Contact
    phone = models.CharField(max_length=15)

    # Address
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    # Career Info
    highest_qualification = models.CharField(max_length=100)
    experience_years = models.PositiveIntegerField(default=0)
    current_job_title = models.CharField(max_length=150, blank=True, null=True)
    skills = models.TextField(help_text="Comma separated skills")

    # Resume
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


from jobs.models import Job

class Application(models.Model):
    STATUS_CHOICES = (
        ('APPLIED', 'Applied'),
        ('REVIEWING', 'Reviewing'),
        ('SHORTLISTED', 'Shortlisted'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('HIRED', 'Hired'),
    )

    candidate = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='APPLIED'
    )

    hr_notes = models.TextField(blank=True, null=True)

    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.candidate} → {self.job} ({self.status})"


from django.db import models

class ParsedResume(models.Model):
    application = models.OneToOneField(
        "candidates.Application",   # or the correct app/model where Application exists
        on_delete=models.CASCADE,
        related_name="parsed_resume"
    )

    skills = models.TextField(blank=True, null=True)
    education = models.TextField(blank=True, null=True)
    experience = models.TextField(blank=True, null=True)

    raw_text = models.TextField(blank=True, null=True)  # full resume text (for debug/audit)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Parsed Resume for Application {self.application.id}"
