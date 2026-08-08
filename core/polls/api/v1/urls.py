from django.urls import path
from .views import (
    PollListCreateAPIView,
    PollDetailAPIView,
    PollVoteAPIView,
    PollResultsAPIView,
    MyPollsAPIView,
    CategoryListAPIView,
    CommentListCreateAPIView,
    CommentDeleteAPIView,
)

urlpatterns = [
    path('', PollListCreateAPIView.as_view(), name='api-poll-list-create'),
    path('me/', MyPollsAPIView.as_view(), name='api-poll-my-polls'),
    path('categories/', CategoryListAPIView.as_view(), name='api-poll-categories'),
    path('<int:pk>/', PollDetailAPIView.as_view(), name='api-poll-detail'),
    path('<int:pk>/vote/', PollVoteAPIView.as_view(), name='api-poll-vote'),
    path('<int:pk>/results/', PollResultsAPIView.as_view(), name='api-poll-results'),
    path('<int:pk>/comments/', CommentListCreateAPIView.as_view(), name='api-poll-comments'),
    path('<int:pk>/comments/<int:comment_id>/', CommentDeleteAPIView.as_view(), name='api-poll-comment-delete'),
]
