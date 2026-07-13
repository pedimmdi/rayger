from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from django.db.models import F

from ...models import Poll, Option, Vote
from .serializers import (
    PollListSerializer,
    PollDetailSerializer,
    PollCreateSerializer,
    PollResultSerializer,
)
from .pagination import PollPagination


class PollListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = PollPagination
    throttle_classes = [ScopedRateThrottle]

    def get_queryset(self):
        return Poll.objects.filter(is_active=True)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PollCreateSerializer
        return PollListSerializer

    def get_throttle_scope(self):
        return 'poll_create' if self.request.method == 'POST' else 'poll_list'

    @property
    def throttle_scope(self):
        return self.get_throttle_scope()


class PollDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        return get_object_or_404(Poll, pk=pk, is_active=True)

    def get(self, request, pk):
        poll = self.get_object(pk)
        serializer = PollDetailSerializer(poll, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, pk):
        poll = self.get_object(pk)
        if poll.author != request.user:
            return Response(
                {"error": "You are not allowed to delete this poll."},
                status=status.HTTP_403_FORBIDDEN
            )
        poll.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PollVoteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)

        if poll.author == request.user:
            return Response(
                {"error": "You cannot vote on your own poll."},
                status=status.HTTP_403_FORBIDDEN
            )

        option_id = request.data.get('option')
        if not option_id:
            return Response(
                {"error": "option field is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        option = get_object_or_404(Option, id=option_id, poll=poll)

        try:
            Vote.objects.create(user=request.user, poll=poll, option=option)
        except IntegrityError:
            return Response(
                {"error": "You have already voted in this poll."},
                status=status.HTTP_400_BAD_REQUEST
            )

        option.votes = F('votes') + 1
        option.save(update_fields=['votes'])

        return Response({"message": "Vote recorded successfully."}, status=status.HTTP_201_CREATED)


class PollResultsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)
        serializer = PollResultSerializer(poll)
        return Response(serializer.data)
