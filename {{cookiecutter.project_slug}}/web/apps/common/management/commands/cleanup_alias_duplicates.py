from collections import defaultdict

from cms.models import Placeholder
from django.core.management.base import BaseCommand
from djangocms_alias.models import AliasContent


class Command(BaseCommand):
    help = (
        "Find and remove duplicate AliasContent entries that share the same "
        "alias and language. Keeps the entry with the most plugins and deletes "
        "empty duplicates."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report duplicates without deleting them.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        # Group AliasContent by (alias_id, language)
        groups = defaultdict(list)
        for ac in AliasContent.objects.all():
            groups[(ac.alias_id, ac.language)].append(ac)

        total_deleted = 0

        for (alias_id, language), contents in sorted(groups.items()):
            if len(contents) <= 1:
                continue

            # Count plugins per AliasContent
            scored = []
            for ac in contents:
                placeholders = Placeholder.objects.filter(
                    object_id=ac.pk,
                    content_type__app_label="djangocms_alias",
                    content_type__model="aliascontent",
                )
                plugin_count = sum(p.cmsplugin_set.count() for p in placeholders)
                scored.append((plugin_count, ac.pk, ac, placeholders))

            # Sort descending by plugin count, then ascending by pk (oldest first)
            scored.sort(key=lambda x: (-x[0], x[1]))
            keeper = scored[0]
            duplicates = scored[1:]

            alias_name = contents[0].alias.static_code or contents[0].alias.pk
            self.stdout.write(
                f"\nAlias '{alias_name}' ({language}): "
                f"{len(contents)} entries found"
            )
            self.stdout.write(
                f"  Keeping AliasContent id={keeper[2].pk} "
                f"({keeper[0]} plugins)"
            )

            for plugin_count, pk, ac, placeholders in duplicates:
                total_deleted += 1
                if dry_run:
                    self.stdout.write(
                        f"  [DRY RUN] Would delete AliasContent id={ac.pk} "
                        f"({plugin_count} plugins)"
                    )
                else:
                    # Delete empty placeholders first, then the AliasContent
                    for p in placeholders:
                        p.cmsplugin_set.all().delete()
                        p.delete()
                    ac.delete()
                    self.stdout.write(
                        f"  Deleted AliasContent id={ac.pk} "
                        f"({plugin_count} plugins)"
                    )

        prefix = "[DRY RUN] " if dry_run else ""
        if total_deleted:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n{prefix}Done. Removed {total_deleted} duplicate "
                    f"AliasContent entries."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("\nNo duplicates found.")
            )
