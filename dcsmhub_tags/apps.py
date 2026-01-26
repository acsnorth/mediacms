from django.apps import AppConfig


class DcsmhubTagsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dcsmhub_tags'

    def ready(self):
        # Import signals so they get regitered
        from . import signals
