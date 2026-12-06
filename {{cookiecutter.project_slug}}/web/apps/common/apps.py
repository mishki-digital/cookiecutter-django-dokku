from django.apps import AppConfig


class FooConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'common'

    def ready(self):
        from django.db.models.signals import post_migrate

        # Connected without ``sender``: an app's permissions are created in
        # that app's own post_migrate, in INSTALLED_APPS order. With
        # ``sender=self`` the sync would run before the apps listed after
        # ``common`` have their permissions, and those would never reach the
        # Redaktor group.
        post_migrate.connect(
            self._sync_redaktor_group,
            dispatch_uid="common.sync_redaktor_group",
        )

    @staticmethod
    def _sync_redaktor_group(sender, **kwargs):
        from django.apps import apps

        from common.permissions import sync_redaktor_group

        # post_migrate is sent once per app that has models. Only sync on the
        # last one, when every app's permissions exist.
        app_configs = [
            ac for ac in apps.get_app_configs() if ac.models_module is not None
        ]
        if app_configs and sender is not app_configs[-1]:
            return

        sync_redaktor_group()
