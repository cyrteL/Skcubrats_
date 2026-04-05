from django.apps import AppConfig
import threading
import sys
import os


class AppConfig(AppConfig):
    name = 'app'

    def ready(self):
        if 'migrate' in sys.argv or 'makemigrations' in sys.argv:
            return
        if 'shell' in sys.argv:
            return
        if os.environ.get('RUN_MAIN') != 'true':
            return
        def run_parser():
            import time
            time.sleep(2)
            from app.additionally_classes import parser
            parser.start()

        thread = threading.Thread(target=run_parser, daemon=True)
        thread.start()