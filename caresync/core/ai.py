import os
import json
from .models import MedicineLog
from twilio.rest import Client
import google.generativeai as genai

GEMINI_API_KEY = "AIzaSyA9Dn-yQHFuiRkPPm7F2k-MTwZIlVOVvwU"
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

GEMINI_MODEL = "models/gemini-2.5-flash"

def calculate_risk(patient):
    logs = MedicineLog.objects.filter(patient=patient)

    missed = logs.filter(status="Missed").count()
    taken = logs.filter(status="Taken").count()

    total = missed + taken

    if total == 0:
        return "Low"

    miss_rate = missed / total

    if miss_rate > 0.5:
        return "High"
    elif miss_rate > 0.2:
        return "Medium"
    else:
        return "Low"
    


def get_alert_message(risk):
    if risk == "High":
        return "⚠️ High Risk! Please follow medicines properly."
    elif risk == "Medium":
        return "⚠️ Medium Risk! Be careful."
    else:
        return "✅ All Good!"
    





def send_sms(message, to):
    sms_client = Client("ACa033b8249f4124bb11bf3a447a415abb", "70f0561602ef5723426f970fccfa8284")

    sms = sms_client.messages.create(
        body=message,
        from_="+19898637751",
        to="+918458870695"
    )
    print(f"Twilio SMS request sent: sid={sms.sid}, status={sms.status}")
    return sms




def agent_decision(patient, missed, taken):
    """
    Try to use Google Gemini API for intelligent decision.
    Falls back to rule-based logic if API fails.
    """
    try:
        if not GEMINI_API_KEY:
            raise Exception("Gemini API key not configured")
            
        prompt = (
            "You are a smart clinical AI assistant for a patient medication dashboard.\n"
            "Analyze the patient's recent adherence summary and return a clean JSON object only.\n"
            "The JSON must include these keys: risk, action, message.\n"
            "- risk should be one of High, Medium, or Low based on missed vs taken doses.\n"
            "- action should be either Send SMS or No action.\n"
            "- message should be a concise, patient-friendly recommendation based on the risk level.\n"
            "Do not output any explanation outside the JSON object.\n"
            "Patient summary:\n"
            f"- missed: {missed}\n"
            f"- taken: {taken}\n"
        )

        response = genai.generate_text(
            model="models/gemini-2.5-flash",
            prompt=prompt,
            temperature=0,
            max_output_tokens=150
        )
        content = response.text.strip()
        
        # Remove markdown code block if present
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            data = {
                "risk": "Medium",
                "action": "No action",
                "message": content
            }

        return data
    
    except Exception as e:
        # Fallback: use intelligent rule-based logic
        print(f"Gemini API failed: {str(e)}. Using fallback rule-based logic.")
        
        total = missed + taken
        
        if total == 0:
            risk = "Low"
            action = "No action"
            message = "No medicine logs yet. Please log your medicine intake."
        elif missed > taken:
            risk = "High"
            action = "Send SMS"
            message = f"Alert: You missed {missed} medicines and took {taken}. Please follow your schedule."
        elif missed > 0:
            risk = "Medium"
            action = "No action"
            message = f"Caution: You missed {missed} medicines. Try to stay on track."
        else:
            risk = "Low"
            action = "No action"
            message = "Great job! You're following your medicine schedule perfectly."
        
        return {
            "risk": risk,
            "action": action,
            "message": message
        }


def chat_assistant_response(message, patient):
    """Return a health assistant reply in the same language as the user's query."""
    try:
        if not GEMINI_API_KEY:
            raise Exception("Gemini API key not configured")

        # Provide health guidance in the same language as the user message.
        prompt = (
            "You are a multilingual health assistant for a patient medication dashboard. "
            "Answer the user's question in the same language the user used. "
            "Use a compassionate, simple tone and focus on medicine adherence, risk, and patient safety. "
            "If the user asks about their risk, explain it clearly. "
            "If the user asks for advice, give practical next steps. "
            "Do not invent medical diagnoses. If the question is outside medication support, reply that you are a medication assistant and suggest contacting a doctor.\n\n"
            f"Patient risk level: {patient.risk_level}\n"
            f"Missed doses: {MedicineLog.objects.filter(patient=patient, status='Missed').count()}\n"
            f"Taken doses: {MedicineLog.objects.filter(patient=patient, status='Taken').count()}\n\n"
            f"User question: {message}\n\n"
            "Answer in the same language as the user question. "
            "Return only the assistant reply text, without JSON or markdown fences."
        )

        response = genai.generate_text(
            model=GEMINI_MODEL,
            prompt=prompt,
            temperature=0,
            max_output_tokens=200
        )

        reply = response.text.strip()
        if not reply:
            raise ValueError("Empty response from Gemini")

        return reply

    except Exception as e:
        print(f"Gemini chat assistant failed: {str(e)}")

        # Fallback: minimal multilingual support by echoing keywords and staying polite.
        lower = message.lower()
        if "risk" in lower or "khatra" in lower or "जोखिम" in lower or "riesgo" in lower:
            if patient.risk_level == "High":
                return "Your risk level is high. Please take your medicines carefully and contact your doctor if needed."
            elif patient.risk_level == "Medium":
                return "Your risk level is medium. Keep taking medicines on time and stay alert."
            else:
                return "Your risk level is low. Continue following your treatment plan."

        if "what" in lower or "kya" in lower or "क्या" in lower or "qué" in lower:
            return "Please take your medicines on time, drink enough water, and consult your doctor if you feel unwell."

        return "I'm here to help with your medication schedule and risk. Please ask about your medicines or health in any language."