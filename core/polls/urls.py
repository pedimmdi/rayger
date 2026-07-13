from django.urls import path
from .views import (
    PollListView,
    PollCreateView,
    PollDetailView,
    PollResultsView,
    PollDeleteView
)

app_name = 'polls'

urlpatterns = [
    path('', PollListView.as_view(), name='poll_list'),
    path('create/', PollCreateView.as_view(), name='poll_create'),
    path('<int:pk>/', PollDetailView.as_view(), name='poll_detail'),
    path('<int:pk>/results/', PollResultsView.as_view(), name='poll_results'),
    path('<int:pk>/delete/', PollDeleteView.as_view(), name='poll_delete'),
]