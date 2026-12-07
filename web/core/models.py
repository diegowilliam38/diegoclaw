from django.conf import settings
from django.db import models


class WebQueryLog(models.Model):
    """Stores web interactions with DiegoClaw AI models in `django.sqlite`."""

    COVERAGE_CHOICES = [
        ('full', 'Full'),
        ('partial', 'Partial'),
        ('blind_spot', 'Blind Spot'),
    ]

    INPUT_MODE_CHOICES = [
        ('text', 'Texto'),
        ('audio', 'Áudio (STT)'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='web_queries',
    )
    session_key = models.CharField(max_length=64, blank=True, default='', db_index=True)
    question = models.TextField()
    skill_name = models.CharField(max_length=100, default='diegoclaw-assistant')
    input_mode = models.CharField(max_length=20, choices=INPUT_MODE_CHOICES, default='text')
    coverage = models.CharField(max_length=20, choices=COVERAGE_CHOICES, default='blind_spot')
    model_used = models.CharField(max_length=80, default='gpt-4o-mini')
    answer = models.TextField()
    sources_json = models.TextField(default='[]')
    evidences_json = models.TextField(default='[]')
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.FloatField(default=0.0)
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Consulta Web'
        verbose_name_plural = 'Consultas Web'

    def __str__(self) -> str:
        return f'[{self.skill_name}] {self.question[:60]}'


class BotConversation(models.Model):
    """Read-only mirror of `conversations` table in `data/db.sqlite`."""

    is_bot_model = True

    id = models.TextField(primary_key=True)
    user_id = models.TextField()
    provider = models.TextField()
    created_at = models.TextField()

    class Meta:
        managed = False
        db_table = 'conversations'
        ordering = ['-created_at']
        verbose_name = 'Conversa Telegram'
        verbose_name_plural = 'Conversas Telegram'


class BotMessage(models.Model):
    """Read-only mirror of `messages` table in `data/db.sqlite`."""

    is_bot_model = True

    id = models.AutoField(primary_key=True)
    conversation_id = models.TextField()
    role = models.TextField()
    content = models.TextField()
    created_at = models.TextField()

    class Meta:
        managed = False
        db_table = 'messages'
        ordering = ['id']
        verbose_name = 'Mensagem Telegram'
        verbose_name_plural = 'Mensagens Telegram'
