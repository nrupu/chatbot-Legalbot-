# bot/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'), 
    path('ask/', views.ask_chatbot_view, name='ask_chatbot'),
    path('summarize-pdf/', views.summarize_pdf_view, name='summarize_pdf'),
]