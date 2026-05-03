# from twilio.rest import Client

# client = Client("ACa033b8249f4124bb11bf3a447a415abb", "70f0561602ef5723426f970fccfa8284")

# message = client.messages.create(
#     body="Hello from AI Healthcare System 🚀",
#     from_="+1 989 863 7751",  # Twilio number
#     to="+918458870695"     # Your number
# )

# print(message.sid)





from twilio.rest import Client

client = Client("ACa033b8249f4124bb11bf3a447a415abb", "70f0561602ef5723426f970fccfa8284")
# client = Client("ACa033b8249f4124bb11bf3a447a415abb","")

call = client.calls.create(
    twiml='<Response><Say  voice="Polly.Aditi" language="hi-IN"></Say></Response>',
    from_="+1 989 863 7751",  # Twilio number
    to="+918458870695" 
)



print("CALL SID:", call.sid)
print("Status:", call.status)