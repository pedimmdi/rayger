from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, View, TemplateView
from django.db import IntegrityError, transaction
from django.db.models import F, Sum, Value, IntegerField
from django.db.models.functions import Coalesce
from django.utils import timezone
from .models import Poll, Option, Vote, Category, Comment
from .forms import PollCreateForm, PollEditForm, CommentForm
from .utils import broadcast_poll_update


def _annotate_votes(queryset):
    return queryset.annotate(
        total_votes=Coalesce(Sum('options__votes'), Value(0), output_field=IntegerField())
    )


class PollListView(ListView):
    model = Poll
    template_name = 'polls/poll_list.html'
    context_object_name = 'polls'
    paginate_by = 10

    def get_queryset(self):
        queryset = _annotate_votes(Poll.objects.filter(is_active=True))

        if self.request.user.is_authenticated:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(is_private=False) | Q(author=self.request.user)
            )
        else:
            queryset = queryset.filter(is_private=False)

        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(question__icontains=query)

        category_slug = self.request.GET.get('category', '').strip()
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        sort = self.request.GET.get('sort', 'newest')
        if sort == 'trending':
            queryset = queryset.order_by('-total_votes', '-created_at')
        elif sort == 'ending_soon':
            queryset = queryset.filter(
                expires_at__isnull=False, expires_at__gt=timezone.now()
            ).order_by('expires_at')
        else:
            queryset = queryset.order_by('-created_at')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['current_query'] = self.request.GET.get('q', '')
        context['current_category'] = self.request.GET.get('category', '')
        context['current_sort'] = self.request.GET.get('sort', 'newest')
        return context


class PollCreateView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def get(self, request):
        form = PollCreateForm()
        return render(request, 'polls/poll_create.html', {'form': form})

    def post(self, request):
        form = PollCreateForm(request.POST)
        if form.is_valid():
            poll = Poll.objects.create(
                question=form.cleaned_data['question'],
                category=form.cleaned_data['category'],
                allow_multiple=form.cleaned_data['allow_multiple'],
                is_private=form.cleaned_data['is_private'],
                expires_at=form.cleaned_data['expires_at'],
                author=request.user
            )

            for option_text in form.cleaned_options:
                Option.objects.create(poll=poll, text=option_text)

            messages.success(request, "The poll was created successfully.")
            return redirect('polls:poll_detail', pk=poll.pk)

        return render(request, 'polls/poll_create.html', {'form': form})


class PollUpdateView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def _get_editable_poll(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)
        if poll.author != request.user:
            return None, "You are not allowed to edit this poll."
        if poll.has_votes:
            return None, "Cannot edit a poll that already has votes."
        return poll, None

    def get(self, request, pk):
        poll, error = self._get_editable_poll(request, pk)
        if error:
            messages.error(request, error)
            return redirect('polls:poll_detail', pk=pk)

        initial = {
            'question': poll.question,
            'category': poll.category,
            'allow_multiple': poll.allow_multiple,
            'is_private': poll.is_private,
            'expires_at': poll.expires_at,
        }
        for i, option in enumerate(poll.options.all()):
            initial[f'option_{i}'] = option.text

        form = PollEditForm(initial=initial)
        return render(request, 'polls/poll_edit.html', {'form': form, 'poll': poll})

    def post(self, request, pk):
        poll, error = self._get_editable_poll(request, pk)
        if error:
            messages.error(request, error)
            return redirect('polls:poll_detail', pk=pk)

        form = PollEditForm(request.POST)
        if form.is_valid():
            poll.question = form.cleaned_data['question']
            poll.category = form.cleaned_data['category']
            poll.allow_multiple = form.cleaned_data['allow_multiple']
            poll.is_private = form.cleaned_data['is_private']
            poll.expires_at = form.cleaned_data['expires_at']
            poll.save()

            poll.options.all().delete()
            for option_text in form.cleaned_options:
                Option.objects.create(poll=poll, text=option_text)

            messages.success(request, "Poll updated successfully.")
            return redirect('polls:poll_detail', pk=poll.pk)

        return render(request, 'polls/poll_edit.html', {'form': form, 'poll': poll})


class PollDetailView(View):
    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        has_voted = False
        is_author = False
        can_vote = False

        if request.user.is_authenticated:
            has_voted = Vote.objects.filter(user=request.user, poll=poll).exists()
            is_author = poll.author_id == request.user.id
            can_vote = not is_author and not has_voted and poll.is_open

        context = {
            'poll': poll,
            'has_voted': has_voted,
            'is_author': is_author,
            'can_vote': can_vote,
            'comments': poll.comments.select_related('user').all(),
            'comment_form': CommentForm() if request.user.is_authenticated else None,
        }
        return render(request, 'polls/poll_detail.html', context)

    def post(self, request, pk):
        if not request.user.is_authenticated:
            messages.error(request, "You must be logged in to vote.")
            return redirect('accounts:login')

        poll = get_object_or_404(Poll, pk=pk, is_active=True)

        if poll.author_id == request.user.id:
            messages.error(request, "You cannot vote on your own poll.")
            return redirect('polls:poll_detail', pk=poll.pk)

        if poll.is_expired:
            messages.error(request, "This poll has closed and is no longer accepting votes.")
            return redirect('polls:poll_detail', pk=poll.pk)

        if Vote.objects.filter(user=request.user, poll=poll).exists():
            messages.error(request, "You have already voted in this poll.")
            return redirect('polls:poll_detail', pk=poll.pk)

        option_ids = request.POST.getlist('option')
        if not option_ids:
            messages.error(request, "Please select an option.")
            return redirect('polls:poll_detail', pk=poll.pk)

        if not poll.allow_multiple and len(option_ids) > 1:
            option_ids = option_ids[:1]

        options = Option.objects.filter(id__in=option_ids, poll=poll)
        if not options.exists():
            messages.error(request, "Invalid option selected.")
            return redirect('polls:poll_detail', pk=poll.pk)

        try:
            with transaction.atomic():
                for option in options:
                    Vote.objects.create(user=request.user, poll=poll, option=option)
                    Option.objects.filter(pk=option.pk).update(votes=F('votes') + 1)
        except IntegrityError:
            messages.error(request, "You have already voted in this poll.")
            return redirect('polls:poll_detail', pk=poll.pk)

        broadcast_poll_update(poll)

        messages.success(request, "Your vote has been recorded.")
        return redirect('polls:poll_results', pk=poll.pk)


class PollResultsView(View):
    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)
        options = list(poll.options.all())
        total_votes = sum(option.votes for option in options)

        chart_data = []
        for option in options:
            percentage = round((option.votes / total_votes * 100), 1) if total_votes > 0 else 0
            option.percentage = percentage
            chart_data.append({
                'label': option.text,
                'votes': option.votes,
                'percentage': percentage,
            })

        context = {
            'poll': poll,
            'options': options,
            'total_votes': total_votes,
            'chart_data': chart_data,
            'is_author': request.user.is_authenticated and poll.author_id == request.user.id,
        }
        return render(request, 'polls/poll_results.html', context)


class PollDeleteView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)

        if poll.author != request.user:
            messages.error(request, "You are not allowed to delete this poll.")
            return redirect('polls:poll_detail', pk=poll.pk)

        poll.is_active = False
        poll.save(update_fields=['is_active'])

        messages.success(request, "Poll deleted successfully.")
        return redirect('polls:poll_list')


class CommentCreateView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        form = CommentForm(request.POST)
        if form.is_valid():
            Comment.objects.create(poll=poll, user=request.user, text=form.cleaned_data['text'])
            messages.success(request, "Comment posted.")
        else:
            messages.error(request, "Comment cannot be empty.")
        return redirect('polls:poll_detail', pk=poll.pk)


class CommentDeleteView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def post(self, request, pk, comment_id):
        comment = get_object_or_404(Comment, pk=comment_id, poll_id=pk)
        if comment.user != request.user:
            messages.error(request, "You are not allowed to delete this comment.")
            return redirect('polls:poll_detail', pk=pk)
        comment.delete()
        messages.success(request, "Comment deleted.")
        return redirect('polls:poll_detail', pk=pk)


class MyPollsView(LoginRequiredMixin, TemplateView):
    template_name = 'polls/my_polls.html'
    login_url = 'accounts:login'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        polls = list(_annotate_votes(
            Poll.objects.filter(author=self.request.user)
        ).order_by('-created_at'))

        active_polls = [p for p in polls if p.is_active]
        total_polls = len(polls)
        total_active = len(active_polls)
        total_votes_received = sum(p.total_votes for p in polls)
        most_voted_poll = max(polls, key=lambda p: p.total_votes) if polls else None

        chart_data = [
            {'label': p.question[:25], 'votes': p.total_votes} for p in active_polls
        ]

        context.update({
            'polls': polls,
            'total_polls': total_polls,
            'total_active': total_active,
            'total_votes_received': total_votes_received,
            'most_voted_poll': most_voted_poll,
            'chart_data': chart_data,
        })
        return context
