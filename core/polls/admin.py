from django.contrib import admin
from .models import Poll, Option, Vote, Category, Comment


class OptionInline(admin.TabularInline):
    model = Option
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ('question', 'author', 'category', 'created_at', 'expires_at', 'allow_multiple', 'is_private', 'is_active')
    list_filter = ('is_active', 'is_private', 'allow_multiple', 'category')
    search_fields = ('question', 'author__email')
    inlines = [OptionInline]


@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = ('text', 'poll', 'votes')
    list_filter = ('poll',)
    search_fields = ('text',)


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'poll', 'option', 'voted_at')
    list_filter = ('poll',)
    readonly_fields = ('user', 'poll', 'option', 'voted_at')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'poll', 'text', 'created_at')
    search_fields = ('text', 'user__email')
