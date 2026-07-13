from rest_framework import serializers
from ...models import Poll, Option, Vote


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ['id', 'text']


class PollListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='author.email', read_only=True)

    class Meta:
        model = Poll
        fields = ['id', 'question', 'author', 'created_at']


class PollDetailSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='author.email', read_only=True)
    options = OptionSerializer(many=True, read_only=True)
    has_voted = serializers.SerializerMethodField()
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = Poll
        fields = ['id', 'question', 'author', 'created_at', 'options', 'has_voted', 'is_author']

    def get_has_voted(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Vote.objects.filter(user=request.user, poll=obj).exists()
        return False

    def get_is_author(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.author_id == request.user.id
        return False


class PollCreateSerializer(serializers.ModelSerializer):
    options = serializers.ListField(
        child=serializers.CharField(max_length=255),
        write_only=True,
        min_length=2,
        max_length=8,
    )

    class Meta:
        model = Poll
        fields = ['id', 'question', 'options']

    def validate_options(self, value):
        cleaned = [text.strip() for text in value if text.strip()]
        if len(cleaned) < 2:
            raise serializers.ValidationError("At least 2 non-empty options are required.")
        if len(cleaned) > 8:
            raise serializers.ValidationError("Maximum 8 options are allowed.")
        return cleaned

    def create(self, validated_data):
        options = validated_data.pop('options')
        request = self.context['request']
        poll = Poll.objects.create(author=request.user, **validated_data)
        Option.objects.bulk_create([Option(poll=poll, text=text) for text in options])
        return poll


class OptionResultSerializer(serializers.ModelSerializer):
    percentage = serializers.SerializerMethodField()

    class Meta:
        model = Option
        fields = ['id', 'text', 'votes', 'percentage']

    def get_percentage(self, obj):
        total = self.context.get('total_votes', 0)
        return round((obj.votes / total * 100), 1) if total > 0 else 0


class PollResultSerializer(serializers.ModelSerializer):
    options = serializers.SerializerMethodField()
    total_votes = serializers.SerializerMethodField()

    class Meta:
        model = Poll
        fields = ['id', 'question', 'total_votes', 'options']

    def get_total_votes(self, obj):
        return sum(option.votes for option in obj.options.all())

    def get_options(self, obj):
        total = self.get_total_votes(obj)
        options = obj.options.all()
        return OptionResultSerializer(options, many=True, context={'total_votes': total}).data
