import random
import string

def generate_patient_id():
    return "PT" + str(random.randint(1000, 9999))

def generate_temp_password():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=6))