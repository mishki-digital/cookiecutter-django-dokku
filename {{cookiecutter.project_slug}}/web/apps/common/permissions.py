import logging

from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import OperationalError, ProgrammingError

logger = logging.getLogger(__name__)


def sync_redaktor_group():
    """Sync the Redaktor group's permissions based on REDAKTOR_PERMISSIONS setting.

    Returns a stats dict: {added: int, removed: int, total: int}.
    """
    try:
        group, created = Group.objects.get_or_create(
            name=settings.REDAKTOR_GROUP_NAME
        )
        if created:
            logger.info("Created group '%s'", settings.REDAKTOR_GROUP_NAME)

        desired_perm_pks = set()
        permission_types = settings.REDAKTOR_PERMISSION_TYPES

        for app_label, models_config in settings.REDAKTOR_PERMISSIONS.items():
            cts = ContentType.objects.filter(app_label=app_label)
            if models_config != "__all__":
                cts = cts.filter(model__in=models_config)

            codenames = []
            for ct in cts:
                for perm_type in permission_types:
                    codenames.append(f"{perm_type}_{ct.model}")

            pks = Permission.objects.filter(
                content_type__app_label=app_label,
                codename__in=codenames,
            ).values_list("pk", flat=True)
            desired_perm_pks.update(pks)

        # Permissions that are not ``{type}_{model}``, e.g. cms.use_structure.
        # They must be part of the desired set, or the sync removes them again.
        for entry in getattr(settings, "REDAKTOR_EXTRA_PERMISSIONS", []):
            app_label, _, codename = entry.partition(".")
            pks = Permission.objects.filter(
                content_type__app_label=app_label,
                codename=codename,
            ).values_list("pk", flat=True)
            desired_perm_pks.update(pks)

        current_perm_pks = set(group.permissions.values_list("pk", flat=True))

        to_add = desired_perm_pks - current_perm_pks
        to_remove = current_perm_pks - desired_perm_pks

        if to_add:
            group.permissions.add(*to_add)
        if to_remove:
            group.permissions.remove(*to_remove)

        stats = {
            "added": len(to_add),
            "removed": len(to_remove),
            "total": len(desired_perm_pks),
        }

        logger.info(
            "Redaktor group synced: %d permissions total, %d added, %d removed",
            stats["total"],
            stats["added"],
            stats["removed"],
        )
        return stats

    except (OperationalError, ProgrammingError) as exc:
        logger.debug(
            "Skipping Redaktor group sync (tables not ready): %s", exc
        )
        return {"added": 0, "removed": 0, "total": 0}
