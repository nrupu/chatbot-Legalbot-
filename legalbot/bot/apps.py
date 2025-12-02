# bot/apps.py

from django.apps import AppConfig
# The core logic for initializing the client is now in rag_setup.py

class BotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'bot'

    # The ready method no longer needs the complex logic, as it's handled 
    # by the top-level imports in rag_setup.py when Django loads the module.
    def ready(self):
        print("Bot app loading RAG assets...")
        # You could optionally force an import here to ensure initialization happens:
        try:
             from . import rag_setup
        except Exception as e:
             print(f"Error during rag_setup import: {e}")