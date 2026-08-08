from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def broadcast_poll_update(poll):
    options = list(poll.options.all())
    total_votes = sum(option.votes for option in options)

    chart_data = []
    for option in options:
        percentage = round((option.votes / total_votes * 100), 1) if total_votes > 0 else 0
        chart_data.append({
            'id': option.id,
            'label': option.text,
            'votes': option.votes,
            'percentage': percentage,
        })

    data = {
        'poll_id': poll.id,
        'total_votes': total_votes,
        'options': chart_data,
    }

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'poll_{poll.id}',
        {
            'type': 'poll_update',
            'data': data,
        }
    )
