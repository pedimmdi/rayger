from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.throttling import ScopedRateThrottle
from django.shortcuts import get_object_or_404
from django.db import IntegrityError, transaction
from django.db.models import F, Sum, Value, IntegerField
from django.db.models.functions import Coalesce
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from ...models import Poll, Option, Vote, Category, Comment
from .serializers import (
    PollListSerializer,
    PollDetailSerializer,
    PollCreateSerializer,
    PollUpdateSerializer,
    PollResultSerializer,
    MyPollSerializer,
    CategorySerializer,
    CommentSerializer,
)
from .pagination import PollPagination
from ...utils import broadcast_poll_update


def _annotate_votes(queryset):
    return queryset.annotate(
        total_votes=Coalesce(Sum('options__votes'), Value(0), output_field=IntegerField())
    )


@extend_schema(
    tags=['Polls'],
    summary='List categories',
)
class CategoryListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(CategorySerializer(Category.objects.all(), many=True).data)


@extend_schema_view(
    get=extend_schema(
        tags=['Polls'],
        summary='List polls',
        description='Returns public polls. Authenticated users also see their own private polls.',
        parameters=[
            OpenApiParameter(name='q', type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='Search in question'),
            OpenApiParameter(name='category', type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='Category slug'),
            OpenApiParameter(name='sort', type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='newest | trending | ending_soon'),
        ],
    ),
    post=extend_schema(
        tags=['Polls'],
        summary='Create poll',
        description='Create a new poll. Requires authentication.',
    ),
)
class PollListCreateAPIView(ListCreateAPIView):
    pagination_class = PollPagination
    throttle_classes = [ScopedRateThrottle]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        queryset = _annotate_votes(Poll.objects.filter(is_active=True))

        # Private polls: only show public ones + user's own private polls
        from django.db.models import Q
        if self.request.user.is_authenticated:
            queryset = queryset.filter(
                Q(is_private=False) | Q(author=self.request.user)
            )
        else:
            queryset = queryset.filter(is_private=False)

        query = self.request.query_params.get('q', '').strip()
        if query:
            queryset = queryset.filter(question__icontains=query)

        category_slug = self.request.query_params.get('category', '').strip()
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        sort = self.request.query_params.get('sort', 'newest')
        if sort == 'trending':
            queryset = queryset.order_by('-total_votes', '-created_at')
        elif sort == 'ending_soon':
            queryset = queryset.filter(
                expires_at__isnull=False, expires_at__gt=timezone.now()
            ).order_by('expires_at')
        else:
            queryset = queryset.order_by('-created_at')

        return queryset

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PollCreateSerializer
        return PollListSerializer

    def get_throttle_scope(self):
        return 'poll_create' if self.request.method == 'POST' else 'poll_list'

    @property
    def throttle_scope(self):
        return self.get_throttle_scope()


@extend_schema_view(
    get=extend_schema(tags=['Polls'], summary='Poll detail'),
    patch=extend_schema(tags=['Polls'], summary='Update poll'),
    delete=extend_schema(tags=['Polls'], summary='Soft delete poll'),
)
class PollDetailAPIView(APIView):
    def get_permissions(self):
        if self.request.method in ['PATCH', 'DELETE']:
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_object(self, pk):
        return get_object_or_404(Poll, pk=pk, is_active=True)

    def get(self, request, pk):
        poll = self.get_object(pk)
        return Response(PollDetailSerializer(poll, context={'request': request}).data)

    def patch(self, request, pk):
        poll = self.get_object(pk)
        if poll.author != request.user:
            return Response({"error": "You are not allowed to edit this poll."}, status=status.HTTP_403_FORBIDDEN)
        if poll.has_votes:
            return Response({"error": "Cannot edit a poll that already has votes."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = PollUpdateSerializer(poll, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(PollDetailSerializer(poll, context={'request': request}).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        poll = self.get_object(pk)
        if poll.author != request.user:
            return Response({"error": "You are not allowed to delete this poll."}, status=status.HTTP_403_FORBIDDEN)

        poll.is_active = False
        poll.save(update_fields=['is_active'])

        return Response({"message": "Poll deleted successfully."}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Polls'],
    summary='Vote on a poll',
    description='Submit one or more option IDs. Requires authentication.',
)
class PollVoteAPIView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'poll_vote'

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)

        if poll.author == request.user:
            return Response({"error": "You cannot vote on your own poll."}, status=status.HTTP_403_FORBIDDEN)

        if poll.is_expired:
            return Response({"error": "This poll has closed."}, status=status.HTTP_400_BAD_REQUEST)

        if Vote.objects.filter(user=request.user, poll=poll).exists():
            return Response({"error": "You have already voted in this poll."}, status=status.HTTP_400_BAD_REQUEST)

        option_ids = request.data.get('options')
        if option_ids is None:
            single = request.data.get('option')
            option_ids = [single] if single else []
        if not isinstance(option_ids, list):
            option_ids = [option_ids]
        option_ids = [oid for oid in option_ids if oid]

        if not option_ids:
            return Response({"error": "options field is required."}, status=status.HTTP_400_BAD_REQUEST)

        if not poll.allow_multiple and len(option_ids) > 1:
            option_ids = option_ids[:1]

        options = Option.objects.filter(id__in=option_ids, poll=poll)
        if not options.exists():
            return Response({"error": "Invalid option(s) selected."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                for option in options:
                    Vote.objects.create(user=request.user, poll=poll, option=option)
                    Option.objects.filter(pk=option.pk).update(votes=F('votes') + 1)
        except IntegrityError:
            return Response({"error": "You have already voted in this poll."}, status=status.HTTP_400_BAD_REQUEST)

        broadcast_poll_update(poll)

        return Response({"message": "Vote recorded successfully."}, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Polls'],
    summary='Poll results',
    description='Returns vote counts and percentages. Public access.',
)
class PollResultsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)
        return Response(PollResultSerializer(poll).data)

@extend_schema(
    tags=['Polls'],
    summary='My polls dashboard',
)
class MyPollsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        polls = list(_annotate_votes(
            Poll.objects.filter(author=request.user)
        ).order_by('-created_at'))

        active_polls = [p for p in polls if p.is_active]
        total_polls = len(polls)
        total_active = len(active_polls)
        total_votes_received = sum(p.total_votes for p in polls)
        most_voted = max(polls, key=lambda p: p.total_votes) if polls else None

        data = {
            "total_polls": total_polls,
            "total_active": total_active,
            "total_votes_received": total_votes_received,
            "most_voted_poll": MyPollSerializer(most_voted).data if most_voted else None,
            "polls": MyPollSerializer(polls, many=True).data,
        }
        return Response(data)


@extend_schema_view(
    get=extend_schema(tags=['Comments'], summary='List comments'),
    post=extend_schema(tags=['Comments'], summary='Add comment'),
)
class CommentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        comments = poll.comments.select_related('user').all()
        return Response(CommentSerializer(comments, many=True).data)

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(poll=poll, user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=['Comments'],
    summary='Delete comment',
)
class CommentDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk, comment_id):
        comment = get_object_or_404(Comment, pk=comment_id, poll_id=pk)
        if comment.user != request.user:
            return Response({"error": "You are not allowed to delete this comment."}, status=status.HTTP_403_FORBIDDEN)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
