import os
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand
from filer.models import File


class Command(BaseCommand):
    help = "Delete files in filer_public that have no corresponding filer_file DB entry, and their thumbnails."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List orphan files without deleting them.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        media_root = settings.MEDIA_ROOT
        filer_public_dir = os.path.join(media_root, "filer_public")
        thumbnails_dir = os.path.join(media_root, "filer_public_thumbnails", "filer_public")

        if not os.path.isdir(filer_public_dir):
            self.stderr.write(f"filer_public directory not found: {filer_public_dir}")
            return

        # Build a set of all file paths currently referenced in the DB
        db_paths = set(
            File.objects.filter(file__startswith="filer_public/")
            .values_list("file", flat=True)
        )

        deleted_files = 0
        deleted_thumbs = 0

        for dirpath, _dirnames, filenames in os.walk(filer_public_dir):
            for filename in filenames:
                abs_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(abs_path, media_root).replace(os.sep, "/")

                if rel_path in db_paths:
                    continue

                # Orphan found
                deleted_files += 1
                if dry_run:
                    self.stdout.write(f"[DRY RUN] orphan: {rel_path}")
                else:
                    os.remove(abs_path)
                    self.stdout.write(f"deleted: {rel_path}")

                # Delete corresponding thumbnail directory
                # Thumbnails live at filer_public_thumbnails/filer_public/<same subpath as file's parent dir>
                file_subdir = os.path.relpath(dirpath, filer_public_dir)
                thumb_dir = os.path.join(thumbnails_dir, file_subdir)
                if os.path.isdir(thumb_dir):
                    deleted_thumbs += 1
                    if dry_run:
                        self.stdout.write(f"[DRY RUN] thumbnail dir: {os.path.relpath(thumb_dir, media_root)}")
                    else:
                        shutil.rmtree(thumb_dir)
                        self.stdout.write(f"deleted thumbnail dir: {os.path.relpath(thumb_dir, media_root)}")

        # Clean up empty directories in filer_public
        if not dry_run:
            for dirpath, dirnames, filenames in os.walk(filer_public_dir, topdown=False):
                if dirpath == filer_public_dir:
                    continue
                if not os.listdir(dirpath):
                    os.rmdir(dirpath)

        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"{prefix}Done. Orphan files: {deleted_files}, thumbnail dirs removed: {deleted_thumbs}"
            )
        )
