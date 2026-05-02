from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Medicine, Notification
import datetime
# from core import send_sms
from core.ai import send_sms   # ✅ import your function


# base_url = "http://127.0.0.1:8000"  # change to your domain in production

dashboard_url ="http://127.0.0.1:8000/patient/dashboard/"


class Command(BaseCommand):
    help = 'Check for medicines due and create notifications'

    def handle(self, *args, **options):
        now = timezone.localtime()
        today = now.date()

        for medicine in Medicine.objects.all():
            if medicine.time:
                scheduled = timezone.make_aware(
                    datetime.datetime.combine(today, medicine.time)
                )

                time_diff = abs((scheduled - now).total_seconds())
                self.stdout.write(
                    f"[DEBUG] now={now.time()} medicine={medicine.name} scheduled={scheduled.time()} "
                    f"patient={medicine.treatment.patient.patient_id} diff={time_diff:.0f}s"
                )

                if time_diff < 3600:  # within 5 minutes
                    patient = medicine.treatment.patient

                    # ✅ Avoid duplicate notification
                    if not Notification.objects.filter(
                        patient=patient,
                        medicine=medicine,
                        scheduled_time__date=today
                    ).exists():

                        Notification.objects.create(
                            patient=patient,
                            medicine=medicine,
                            scheduled_time=scheduled
                        )

                        # 🔥 SEND SMS HERE
                        try:
                            if patient.phone:
                                message = (
                                    f"⏰ Reminder: {patient.user.username}, "
                                    f"take {medicine.name} now "
                                    f"({medicine.time.strftime('%I:%M %p')})"
                                     f"👉 Open Dashboard: {dashboard_url}"
                                )

                                send_sms(message, "+918458870695")

                                self.stdout.write(
                                    f"SMS sent to +918458870695 for {medicine.name}"
                                )
                            else:
                                self.stdout.write(
                                    f"No phone number for patient {patient.patient_id}, SMS not sent"
                                )

                        except Exception as e:
                            self.stdout.write(f"SMS Error: {e}")

                        self.stdout.write(
                            f'Created notification for {patient.patient_id} - {medicine.name}'
                        )