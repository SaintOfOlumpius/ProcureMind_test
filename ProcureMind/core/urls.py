from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_csv, name='upload_csv'),
    path('train/', views.train_model, name='train_model'),
    path('train-forecast/', views.train_forecast_model, name='train_forecast_model'),
    path('predict/', views.predict_risk, name='predict_risk'),
    path('api/dashboard-data/', views.dashboard_data, name='dashboard_data'),
]

