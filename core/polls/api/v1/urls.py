from django.urls import path
from .views import (
    PollListCreateAPIView,
    PollDetailAPIView,
    PollVoteAPIView,
    PollResultsAPIView,
)

urlpatterns = [
    path('', PollListCreateAPIView.as_view(), name='api-poll-list-create'),
    path('<int:pk>/', PollDetailAPIView.as_view(), name='api-poll-detail'),
    path('<int:pk>/vote/', PollVoteAPIView.as_view(), name='api-poll-vote'),
    path('<int:pk>/results/', PollResultsAPIView.as_view(), name='api-poll-results'),
]