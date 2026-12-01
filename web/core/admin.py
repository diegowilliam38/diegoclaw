from django.contrib import admin
from .models import WebQueryLog


@admin.register(WebQueryLog)
class WebQueryLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'skill_name', 'input_mode', 'coverage', 'model_used', 'latency_ms', 'created_at')
    list_filter = ('skill_name', 'input_mode', 'coverage', 'model_used')
    search_fields = ('question', 'answer')
    readonly_fields = ('created_at',)
