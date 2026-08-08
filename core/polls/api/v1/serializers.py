from rest_framework import serializers
from django.utils import timezone
from ...models import Poll, Option, Vote, Category, Comment


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ['id', 'text']


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'user', 'text', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class PollListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='author.email', read_only=True)
    category = CategorySerializer(read_only=True)
    total_votes = serializers.IntegerField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Poll
        fields = [
            'id', 'question', 'author', 'category', 'created_at',
            'expires_at', 'allow_multiple', 'is_private', 'is_active',
            'total_votes', 'is_expired',
        ]


class PollDetailSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='author.email', read_only=True)
    category = CategorySerializer(read_only=True)
    options = OptionSerializer(many=True, read_only=True)
    comments = CommentSerializer(many=True, read_only=True)
    has_voted = serializers.SerializerMethodField()
    is_author = serializers.SerializerMethodField()
    is_expired = serializers.BooleanField(read_only=True)
    can_vote = serializers.SerializerMethodField()

    class Meta:
        model = Poll
        fields = [
            'id', 'question', 'author', 'category', 'created_at', 'expires_at',
            'allow_multiple', 'is_private', 'options', 'comments',
            'has_voted', 'is_author', 'is_expired', 'can_vote',
        ]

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

    def get_can_vote(self, obj):
        return not self.get_is_author(obj) and not self.get_has_voted(obj) and obj.is_open



class PollCreateSerializer(serializers.ModelSerializer):
    options = serializers.ListField(
        child=serializers.CharField(max_length=255),
        write_only=True,
        min_length=2,
        max_length=8,
    )

    class Meta:
        model = Poll
        fields = ['id', 'question', 'category', 'allow_multiple', 'is_private', 'expires_at', 'options']

    def validate_options(self, value):
        cleaned = [text.strip() for text in value if text.strip()]
        if len(cleaned) < 2:
            raise serializers.ValidationError("At least 2 non-empty options are required.")
        if len(cleaned) > 8:
            raise serializers.ValidationError("Maximum 8 options are allowed.")
        return cleaned

    def validate_expires_at(self, value):
        if value and value <= timezone.now():
            raise serializers.ValidationError("Expiration date must be in the future.")
        return value

    def create(self, validated_data):
        options = validated_data.pop('options')
        request = self.context['request']
        poll = Poll.objects.create(author=request.user, **validated_data)
        Option.objects.bulk_create([Option(poll=poll, text=text) for text in options])
        return poll


class PollUpdateSerializer(serializers.ModelSerializer):
    options = serializers.ListField(
        child=serializers.CharField(max_length=255),
        write_only=True,
        min_length=2,
        max_length=8,
    )

    class Meta:
        model = Poll
        fields = ['question', 'category', 'allow_multiple', 'is_private', 'expires_at', 'options']

    def validate_options(self, value):
        cleaned = [text.strip() for text in value if text.strip()]
        if len(cleaned) < 2:
            raise serializers.ValidationError("At least 2 non-empty options are required.")
        if len(cleaned) > 8:
            raise serializers.ValidationError("Maximum 8 options are allowed.")
        return cleaned

    def validate_expires_at(self, value):
        if value and value <= timezone.now():
            raise serializers.ValidationError("Expiration date must be in the future.")
        return value

    def update(self, instance, validated_data):
        options = validated_data.pop('options')
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        instance.options.all().delete()
        Option.objects.bulk_create([Option(poll=instance, text=text) for text in options])
        return instance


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


class MyPollSerializer(serializers.ModelSerializer):
    total_votes = serializers.IntegerField(read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Poll
        fields = [
            'id', 'question', 'category', 'created_at', 'expires_at',
            'is_active', 'is_private', 'total_votes'
        ]
