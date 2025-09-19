from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('contact/', views.contact_us, name='contact'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('symptom-checker/', views.symptom_checker, name='symptom_checker'),
    path('history/', views.history, name='history'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('chatbot/', views.chatbot, name='chatbot'),
    path('clear_chat/', views.clear_chat, name='clear_chat'),
]
