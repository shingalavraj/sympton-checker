
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Symptom, SymptomCheck, ContactMessage
from .forms import ContactForm
import joblib
import os
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
import traceback
from django.core.mail import send_mail
from django.conf import settings
from dotenv import load_dotenv
from django.http import JsonResponse
import google.generativeai as genai 
from google.generativeai.types import HarmCategory, HarmBlockThreshold

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
GEMINI_MODEL_NAME = 'gemini-2.5-flash'
try:
    gemini_model = genai.GenerativeModel(
        GEMINI_MODEL_NAME,
        safety_settings={
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }
    )
except Exception as e:
    print(f"Error initializing Gemini model: {e}")
    gemini_model = None
# Load the ML model once
MODEL_PATH = os.path.join(settings.BASE_DIR, 'ml_model', 'symptom_checker_model_knn.pkl')
model = joblib.load(MODEL_PATH)

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password1')
            # Authenticate the user first
            user = authenticate(username=username, password=raw_password)
            if user:
                login(request, user)  # Now login works safely
                return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    return redirect('home')



def home(request):
    return render(request, 'home.html')



def contact_us(request):
    form = ContactForm(request.POST or None)
    if form.is_valid():
        contact = form.save()

        # Send email to site owner
        subject = f"New Contact Message from {contact.name}"
        message = f"""
        You have received a new message from your website contact form.

        Name: {contact.name}
        Email: {contact.email}
        Message:
        {contact.message}
        """
        recipient_list = ['shingalavraj2@gmail.com']  # <-- your email here

        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipient_list)

        return render(request, 'contact.html', {'form': ContactForm(), 'success': True})
    return render(request, 'contact.html', {'form': form})


@login_required
def dashboard(request):
    return render(request, 'dashboard.html')
@login_required
def symptom_checker(request):
    symptoms = Symptom.objects.all()
    result = None
    
    if request.method == "POST":
        selected_ids = request.POST.getlist("symptoms")

        if not selected_ids:
            messages.warning(request, "Please select at least one symptom.")
            return render(request, 'symptom_checker.html', {"symptoms": symptoms})

        selected_symptoms = [Symptom.objects.get(id=s).name for s in selected_ids]

        # Convert to binary input vector
        all_symptoms = [s.name for s in symptoms]
        input_vector = [1 if symptom in selected_symptoms else 0 for symptom in all_symptoms]

        # Make prediction
        try:
            prediction = model.predict([input_vector])[0]
            result = prediction
        except Exception as e:
            result = "Unable to predict: " + str(e)

        # Save to history
        check = SymptomCheck.objects.create(user=request.user, result=result)
        check.symptoms.set(selected_ids)
        check.save()

    return render(request, 'symptom_checker.html', {"symptoms": symptoms, "result": result})


@login_required
def history(request):
    checks = SymptomCheck.objects.filter(user=request.user).order_by('-checked_at')
    return render(request, 'history.html', {'checks': checks})

@login_required
def chatbot(request):
    chat_history = request.session.get('chat_history', [])

    if request.method == "POST":
        user_message = request.POST.get("message", "")
        if user_message:
            if not gemini_model:
                return JsonResponse({"reply": "Chatbot is currently unavailable. Please try again later."})
            try:
                current_chat_history = chat_history[:] 
                current_chat_history.append({'role': 'user', 'parts': [{'text': user_message}]})
                chat = gemini_model.start_chat(history=current_chat_history)
                response = chat.send_message(user_message)
                bot_reply = response.text.strip()

                chat_history.append({'role': 'user', 'parts': [{'text': user_message}]})
                chat_history.append({'role': 'model', 'parts': [{'text': bot_reply}]})
                
                request.session['chat_history'] = chat_history
                request.session.modified = True

                return JsonResponse({"reply": bot_reply})

            except Exception as e:
                traceback.print_exc() 
                return JsonResponse({"reply": f"AI error: {str(e)}"})
    
    display_messages = []
    for msg_data in chat_history:
        text_content = ""
        if 'parts' in msg_data and msg_data['parts']:
            for part in msg_data['parts']:
                if 'text' in part:
                    text_content += part['text'] + " "
        display_messages.append({
            'sender': msg_data.get('role'),
            'text': text_content.strip()
        })
    
    return render(request, 'chatbot.html', {
        'username':request.session.get('username'),
        'email':request.session.get('email'),
        'chat_history': display_messages
    })

@login_required
def clear_chat(request):
    if request.method == 'POST':
        if 'chat_history' in request.session:
            del request.session['chat_history']
            request.session.modified = True
            return JsonResponse({"status": "success", "message": "Chat history cleared."})
        return JsonResponse({"status": "info", "message": "Chat history already empty."})
    return JsonResponse({"status": "error", "message": "Invalid request method."}, status=405)