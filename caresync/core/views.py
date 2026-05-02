from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash

from .models import *
from .utils import generate_patient_id, generate_temp_password





def doctor_login(request):
    if request.method == "POST":
        u = request.POST["username"]
        p = request.POST["password"]

        user = authenticate(username=u, password=p)

        if user and user.is_doctor:
            login(request, user)
            return redirect("/doctor/dashboard/")
    
    return render(request, "doctor_login.html")



@login_required
def doctor_dashboard(request):
    try:
        doctor = Doctor.objects.get(user=request.user)
    except Doctor.DoesNotExist:
        return redirect("/doctor/register/")  # safety fallback

    patients = Patient.objects.all()

    return render(request, "doctor_dashboard.html", {"patients": patients})







@login_required
def create_or_get_patient(request):
    if request.method == "POST":
        pid = request.POST.get("patient_id")

        # If patient exists
        if pid:
            try:
                patient = Patient.objects.get(patient_id=pid)
                return redirect(f"/doctor/add-treatment/{patient.patient_id}/")
            except:
                pass

        # Create new patient
        age = request.POST["age"]

        patient_id = generate_patient_id()
        temp_password = generate_temp_password()

        user = User.objects.create(
            username=patient_id,
            password=make_password(temp_password),
            is_patient=True
        )

        patient = Patient.objects.create(
            user=user,
            patient_id=patient_id,
            age=age
        )

        return render(request, "success.html", {
            "patient_id": patient_id,
            "password": temp_password
        })

    return render(request, "create_patient.html")




@login_required
def add_treatment(request, patient_id):
    patient = Patient.objects.get(patient_id=patient_id)
    doctor = Doctor.objects.get(user=request.user)

    if request.method == "POST":
        disease = request.POST["disease"]

        treatment = Treatment.objects.create(
            patient=patient,
            doctor=doctor,
            disease=disease
        )

        return redirect(f"/doctor/add-medicine/{treatment.id}/")

    return render(request, "add_treatment.html", {"patient": patient})



@login_required
def add_medicine(request, treatment_id):
    treatment = Treatment.objects.get(id=treatment_id)

    if request.method == "POST":
        Medicine.objects.create(
            treatment=treatment,
            name=request.POST["name"],
            dosage=request.POST["dosage"],

            # ❗ use new field
            time_of_day=request.POST["time_of_day"],

            # optional time
            time=request.POST.get("time") or None,

            priority=request.POST["priority"]
        )

    return render(request, "add_medicine.html", {"treatment": treatment})





def patient_login(request):
    if request.method == "POST":
        pid = request.POST["patient_id"]
        password = request.POST["password"]

        user = authenticate(username=pid, password=password)

        if user and user.is_patient:
            login(request, user)
            return redirect("/patient/dashboard/")
    
    return render(request, "patient_login.html")




from django.db.models import Prefetch
from collections import defaultdict
from django.contrib.auth.decorators import login_required

@login_required
def patient_dashboard(request):
    patient = Patient.objects.get(user=request.user)

    if patient.must_change_password:
        return redirect("/patient/change-password/")

    treatments = Treatment.objects.filter(patient=patient).prefetch_related('medicine_set')

    # ✅ Group medicines by time_of_day
    grouped_data = []

    for t in treatments:
        time_group = defaultdict(list)

        for m in t.medicine_set.all():
            time_group[m.time_of_day].append(m)

        grouped_data.append({
            "treatment": t,
            "grouped_medicines": dict(time_group)
        })

    all_logs = MedicineLog.objects.filter(patient=patient)
    recent_logs = all_logs.order_by('-timestamp')[:5]
    taken = all_logs.filter(status="Taken").count()
    missed = all_logs.filter(status="Missed").count()
    total = taken + missed
    adherence_score = int((taken / total) * 100) if total else 0
    adherence_tag = "On Track" if adherence_score >= 85 else "At Risk" if adherence_score >= 65 else "High Risk"

    # Get unread notifications
    notifications = Notification.objects.filter(patient=patient, is_read=False).order_by('scheduled_time')

    return render(request, "patient_dashboard.html", {
        "data": grouped_data,
        "adherence_score": adherence_score,
        "adherence_tag": adherence_tag,
        "recent_logs": recent_logs,
        "taken": taken,
        "missed": missed,
        "total_actions": total,
        "notifications": notifications
    })





from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import *
from .ai import calculate_risk, get_alert_message, send_sms, agent_decision, chat_assistant_response

import json

@login_required
def update_medicine_status(request):
    try:
        if request.method == "POST":
            medicine_id = request.POST.get("medicine_id")
            status = request.POST.get("status")

            if not medicine_id or not status:
                return JsonResponse({
                    "error": "Missing medicine_id or status",
                    "risk": "Low"
                }, status=400)

            patient = Patient.objects.get(user=request.user)
            medicine = Medicine.objects.get(id=medicine_id)

            # ✅ 1. Save log
            MedicineLog.objects.create(
                medicine=medicine,
                patient=patient,
                status=status
            )

            # ✅ 2. Get updated data
            logs = MedicineLog.objects.filter(patient=patient)
            missed = logs.filter(status="Missed").count()
            taken = logs.filter(status="Taken").count()

            # 🔥 3. AGENTIC AI DECISION HERE
            data = agent_decision(patient, missed, taken)
            print(f"Agent decision data: {data}")

            risk = data.get("risk", "Medium")
            action = data.get("action", "No action")
            message = data.get("message", "")
            
            print(f"Extracted - Risk: {risk}, Action: {action}, Message: {message}")

            # ✅ 4. Save risk
            patient.risk_level = risk
            patient.save()

            # 🔥 5. ACTION BY AI (only if phone is available)
    # 🔥 5. ACTION BY AI
            if risk.lower() == "high":
                try:
                    send_sms(
                        f"🚨 AI Alert: {patient.user.username}, you are at HIGH risk. Please take your medicines immediately!",
                        "+918458870695"
                    )
                except Exception as sms_error:
                    print(f"SMS Error: {sms_error}")

       



            

            return JsonResponse({
                "message": "Saved",
                "risk": risk,
                "action": action,
                "agent_message": message,
                "missed": missed,
                "taken": taken
            })
        


    except Medicine.DoesNotExist:
        return JsonResponse({
            "error": "Medicine not found",
            "risk": "Low"
        }, status=404)
    except Patient.DoesNotExist:
        return JsonResponse({
            "error": "Patient not found",
            "risk": "Low"
        }, status=404)
    except Exception as e:
        print(f"Error in update_medicine_status: {str(e)}")
        return JsonResponse({
            "error": f"Server error: {str(e)}",
            "risk": "Low"
        }, status=500)

@login_required
def change_password(request):
    if request.method == "POST":
        new_password = request.POST["password"]

        user = request.user
        user.set_password(new_password)
        user.save()

        patient = Patient.objects.get(user=user)
        patient.must_change_password = False
        patient.save()

        update_session_auth_hash(request, user)

        return redirect("/patient/dashboard/")

    return render(request, "change_password.html")


# @login_required
def patient_analytics(request):
    from datetime import timedelta
    from django.utils import timezone
    
    patient = Patient.objects.get(user=request.user)
    
    # Get logs from last 7 days
    seven_days_ago = timezone.now().date() - timedelta(days=7)
    logs = MedicineLog.objects.filter(
        patient=patient,
        date__gte=seven_days_ago
    ).order_by('date')
    
    # Calculate 7-day adherence data
    daily_data = {}
    for i in range(7):
        day = seven_days_ago + timedelta(days=i)
        daily_data[str(day)] = {'taken': 0, 'missed': 0}
    
    for log in logs:
        day_key = str(log.date)
        # Initialize if key doesn't exist
        if day_key not in daily_data:
            daily_data[day_key] = {'taken': 0, 'missed': 0}
        
        if log.status == "Taken":
            daily_data[day_key]['taken'] += 1
        else:
            daily_data[day_key]['missed'] += 1
    
    # Overall statistics
    all_logs = MedicineLog.objects.filter(patient=patient)
    total_taken = all_logs.filter(status="Taken").count()
    total_missed = all_logs.filter(status="Missed").count()
    total = total_taken + total_missed
    adherence_rate = int((total_taken / total) * 100) if total else 0
    
    # Risk level assessment
    risk_level = patient.risk_level
    
    # Determine if clinical alert needed
    clinical_alert = adherence_rate < 60
    
    return render(request, "patient_analytics.html", {
        "patient": patient,
        "daily_data": daily_data,
        "total_taken": total_taken,
        "total_missed": total_missed,
        "adherence_rate": adherence_rate,
        "risk_level": risk_level,
        "clinical_alert": clinical_alert
    })



def home(request):
    return redirect("/doctor/login/")



from django.contrib.auth.hashers import make_password
def doctor_register(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        specialization = request.POST["specialization"]

        # ✅ CHECK FIRST
        if User.objects.filter(username=username).exists():
            return render(request, "doctor_register.html", {
                "error": "Username already exists"
            })

        user = User.objects.create_user(
            username=username,
            password=password
        )
        user.is_doctor = True
        user.save()

        Doctor.objects.create(
            user=user,
            specialization=specialization
        )

        return redirect("/doctor/login/")

    return render(request, "doctor_register.html")





from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
@login_required
def ai_assistant(request):
    if request.method == "POST":
        data = json.loads(request.body)
        message = data.get("message", "").strip()

        patient = Patient.objects.get(user=request.user)
        reply = chat_assistant_response(message, patient)

        return JsonResponse({"reply": reply})

    return JsonResponse({"error": "Invalid request method"}, status=405)






