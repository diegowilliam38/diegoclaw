"""
Database router isolating Django's own tables in `default` (data/django.sqlite)
from DiegoClaw's Telegram bot database in `bot_db` (data/db.sqlite).
"""


class BotDatabaseRouter:
    """Routes unmanaged BotConversation/BotMessage models to `bot_db`."""

    def db_for_read(self, model, **hints):
        if getattr(model, 'is_bot_model', False):
            return 'bot_db'
        return None

    def db_for_write(self, model, **hints):
        if getattr(model, 'is_bot_model', False):
            return 'bot_db'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        is_bot_1 = getattr(obj1, 'is_bot_model', False)
        is_bot_2 = getattr(obj2, 'is_bot_model', False)
        if is_bot_1 or is_bot_2:
            return is_bot_1 == is_bot_2
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if db == 'bot_db':
            return False
        if model_name in {'botconversation', 'botmessage'}:
            return False
        return None
