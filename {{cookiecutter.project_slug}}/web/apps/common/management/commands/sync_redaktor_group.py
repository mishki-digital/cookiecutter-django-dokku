from django.conf import settings
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from common.permissions import sync_redaktor_group


class Command(BaseCommand):
    help = "Sync the Redaktor group permissions based on REDAKTOR_PERMISSIONS setting."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would change without modifying the database.",
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="List individual permissions per app.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        verbose = options["verbose"]
        permission_types = settings.REDAKTOR_PERMISSION_TYPES

        if verbose:
            for app_label, models_config in settings.REDAKTOR_PERMISSIONS.items():
                cts = ContentType.objects.filter(app_label=app_label)
                if models_config != "__all__":
                    cts = cts.filter(model__in=models_config)

                codenames = []
                for ct in cts:
                    for perm_type in permission_types:
                        codenames.append(f"{perm_type}_{ct.model}")

                perms = Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename__in=codenames,
                ).select_related("content_type")

                if perms:
                    self.stdout.write(self.style.MIGRATE_HEADING(f"\n  {app_label}"))
                    for perm in perms.order_by("codename"):
                        self.stdout.write(f"    {perm.codename}")

        if dry_run:
            from django.contrib.auth.models import Group

            group = Group.objects.filter(
                name=settings.REDAKTOR_GROUP_NAME
            ).first()
            current_pks = (
                set(group.permissions.values_list("pk", flat=True))
                if group
                else set()
            )

            desired_pks = set()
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
                desired_pks.update(pks)

            to_add = desired_pks - current_pks
            to_remove = current_pks - desired_pks

            self.stdout.write(
                self.style.WARNING(
                    f"\n[DRY RUN] Would add {len(to_add)}, "
                    f"remove {len(to_remove)}, "
                    f"total {len(desired_pks)} permissions"
                )
            )
        else:
            stats = sync_redaktor_group()
            self.stdout.write(
                self.style.SUCCESS(
                    f"\nSynced Redaktor group: {stats['total']} permissions total, "
                    f"{stats['added']} added, {stats['removed']} removed"
                )
            )
