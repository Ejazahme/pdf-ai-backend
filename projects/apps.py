from django.apps import AppConfig


class ProjectsConfig(AppConfig):
    name = "projects"

    def ready(self):
        # Connect MongoDB when the app is ready
        from core.db import connect_mongodb
        connect_mongodb()
