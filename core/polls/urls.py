from django.urls import path
from .views import (
    PollListView,
    PollCreateView,
    PollUpdateView,
    PollDetailView,
    PollResultsView,
    PollDeleteView,
    MyPollsView,
    CommentCreateView,
    CommentDeleteView,
)

app_name = 'polls'

urlpatterns = [
    path('', PollListView.as_view(), name='poll_list'),
    path('create/', PollCreateView.as_view(), name='poll_create'),
    path('me/', MyPollsView.as_view(), name='my_polls'),
    path('<int:pk>/', PollDetailView.as_view(), name='poll_detail'),
    path('<int:pk>/edit/', PollUpdateView.as_view(), name='poll_edit'),
    path('<int:pk>/results/', PollResultsView.as_view(), name='poll_results'),
    path('<int:pk>/delete/', PollDeleteView.as_view(), name='poll_delete'),
    path('<int:pk>/comments/', CommentCreateView.as_view(), name='comment_create'),
    path('<int:pk>/comments/<int:comment_id>/delete/', CommentDeleteView.as_view(), name='comment_delete'),
]
