from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('generate/', views.generate, name='generate'),
    path('api/outcome/', views.api_outcome, name='api_outcome'),
    path('api/attractions/', views.api_outcome, name='api_attractions'),
]
