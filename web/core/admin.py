from django.contrib import admin
from .models import WebQueryLog


@admin.register(WebQueryLog)
class WebQueryLogAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'skill_name', 'input_mode', 'coverage',
        'model_used', 'prompt_tokens', 'completion_tokens',
        'estimated_cost_usd', 'latency_ms', 'created_at',
    )
    list_filter = ('skill_name', 'input_mode', 'coverage', 'model_used')
    search_fields = ('question', 'answer', 'session_key')
    readonly_fields = ('created_at',)
