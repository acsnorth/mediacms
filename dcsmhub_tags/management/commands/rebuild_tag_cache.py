# dcsmhub_tags/management/commands/rebuild_tag_cache.py

from django.core.management.base import BaseCommand
from files.models import Tag
from dcsmhub_tags.utils import generate_tag_thumbnail


class Command(BaseCommand):
    help = (
        "Recalculate media_count for all tags and generate a listings_thumbnail "
        "for any tag that does not already have one."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--only-missing-thumbnail",
            action="store_true",
            help="Only generate thumbnails for tags missing listings_thumbnail; "
                 "skip media_count recalculation.",
        )
        parser.add_argument(
            "--quiet",
            action="store_true",
            help="Reduce output verbosity.",
        )

    def handle(self, *args, **options):
        only_thumb = options["only_missing_thumbnail"]
        quiet = options["quiet"]

        qs = Tag.objects.all()
        total = qs.count()
        updated_counts = 0
        created_thumbs = 0

        if not quiet:
            self.stdout.write(f"Processing {total} tag(s)...")

        for tag in qs.iterator():
            if not only_thumb:
                old_count = tag.media_count
                tag.update_tag_media()
                if tag.media_count != old_count:
                    updated_counts += 1
                    if not quiet:
                        self.stdout.write(
                            f"[COUNT] {tag.title}: {old_count} -> {tag.media_count}"
                        )

            # Always try to create a thumbnail if missing
            if generate_tag_thumbnail(tag):
                created_thumbs += 1
                if not quiet:
                    self.stdout.write(f"[THUMB] {tag.title}: thumbnail set")

        if not quiet:
            if not only_thumb:
                self.stdout.write(f"Updated counts for {updated_counts} tag(s).")
            self.stdout.write(f"Created thumbnails for {created_thumbs} tag(s).")
            self.stdout.write("Done.")

