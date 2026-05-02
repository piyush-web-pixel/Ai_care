import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser

# Custom User
class User(AbstractUser):
    is_doctor = models.BooleanField(default=False)
    is_patient = models.BooleanField(default=False)


# Doctor
class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    specialization = models.CharField(max_length=100)

    def __str__(self):
        return self.user.username


# Patient
class Patient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    patient_id = models.CharField(max_length=20, unique=True)
    age = models.IntegerField()
    must_change_password = models.BooleanField(default=True)
    risk_level = models.CharField(max_length=10, default="Low")
    phone = models.CharField(max_length=15)

    def __str__(self):
        return self.patient_id


# Treatment
class Treatment(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    disease = models.CharField(max_length=200)
    notes = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

class Medicine(models.Model):
    TIME_CHOICES = [
        ('Morning', 'Morning'),
        ('Afternoon', 'Afternoon'),
        ('Night', 'Night'),
    ]

    treatment = models.ForeignKey(Treatment, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    dosage = models.CharField(max_length=50)

    time = models.TimeField(null=True, blank=True)

    # ✅ ADD DEFAULT HERE
    time_of_day = models.CharField(
        max_length=10,
        choices=TIME_CHOICES,
        default='Morning'
    )

    priority = models.CharField(max_length=10)





class MedicineLog(models.Model):
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)

    status = models.CharField(max_length=10)  # Taken / Missed
    timestamp = models.DateTimeField(auto_now_add=True)
    scheduled_time = models.DateTimeField()

    def __str__(self):
        return f"{self.patient.patient_id} - {self.medicine.name} - {self.status}"


class Notification(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    scheduled_time = models.DateTimeField()
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.patient.patient_id} - {self.medicine.name}"