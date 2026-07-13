from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, View
from django.db import models, IntegrityError
from django.db.models import F
from .models import Poll, Option, Vote
from .forms import PollCreateForm


class PollListView(ListView):
    model = Poll
    template_name = 'polls/poll_list.html'
    context_object_name = 'polls'
    ordering = ['-created_at']
    paginate_by = 100

    def get_queryset(self):
        return Poll.objects.filter(is_active=True)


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
                author=request.user
            )

            for option_text in form.cleaned_options:
                Option.objects.create(poll=poll, text=option_text)

            messages.success(request, "the poll was created successfully")
            return redirect('polls:poll_detail', pk=poll.pk)

        return render(request, 'polls/poll_create.html', {'form': form})


class PollDetailView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def get(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        has_voted = Vote.objects.filter(user=request.user, poll=poll).exists()
        is_author = poll.author == request.user

        context = {
            'poll': poll,
            'has_voted': has_voted,
            'is_author': is_author,
        }
        return render(request, 'polls/poll_detail.html', context)

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk, is_active=True)

        if poll.author == request.user:
            messages.error(request, "you cannot vote on your own poll")
            return redirect('polls:poll_detail', pk=poll.pk)

        option_id = request.POST.get('option')
        if not option_id:
            messages.error(request, "please select an option")
            return redirect('polls:poll_detail', pk=poll.pk)

        option = get_object_or_404(Option, id=option_id, poll=poll)

        try:
            Vote.objects.create(user=request.user, poll=poll, option=option)
        except IntegrityError:
            messages.error(request, "you have already voted in this poll")
            return redirect('polls:poll_detail', pk=poll.pk)

        option.votes = F('votes') + 1
        option.save(update_fields=['votes'])

        messages.success(request, "your vote has been recorded")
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
        }
        return render(request, 'polls/poll_results.html', context)


class PollDeleteView(LoginRequiredMixin, View):
    login_url = 'accounts:login'

    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)

        if poll.author != request.user:
            messages.error(request, "you are not allowed to delete this poll")
            return redirect('polls:poll_detail', pk=poll.pk)

        poll.delete()
        messages.success(request, "poll deleted successfully")
        return redirect('polls:poll_list')
