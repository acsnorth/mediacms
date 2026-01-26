from typing import Optional

from django.core.management.base import BaseCommand
from django.db import transaction, IntegrityError
from django.apps import apps

from files.models.media import Media


# Use the same Tag model the importers use
TagModel = apps.get_model("files", "Tag")


def add_tag_to_media(media_obj: Media, canon: str) -> Optional[object]:
    """
    Attach a single canonical tag string to a Media instance.

    - Uses TagModel(title=...) just like the importers.
    - Handles optional Tag.user field if present and non-nullable.
    - Safe under races (IntegrityError → refetch).
    """
    if not canon or not hasattr(media_obj, "tags"):
        return None

    # Detect whether TagModel has a required "user" field
    tag_fields = {f.name: f for f in TagModel._meta.get_fields()}
    user_field = tag_fields.get("user")
    user_required = bool(
        user_field and hasattr(user_field, "null") and not user_field.null
    )

    tag_obj = TagModel._base_manager.filter(title__iexact=canon).first()
    if not tag_obj:
        try:
            create_kwargs = {"title": canon}
            # If Tag.user is required, use the media's owner/user if present
            owner = getattr(media_obj, "user", None)
            if user_required and owner is not None:
                create_kwargs["user"] = owner
            tag_obj = TagModel._base_manager.create(**create_kwargs)
        except IntegrityError:
            # Race on unique constraint; refetch
            tag_obj = TagModel._base_manager.filter(title__iexact=canon).first()
            if not tag_obj:
                return None

    media_obj.tags.add(tag_obj)
    return tag_obj


class Command(BaseCommand):
    """
    Add a tag to all Media instances that already have another tag.

    Default behavior:
        from-tag: dc2025wed0827
        to-tag:   dc2025
    """

    help = (
        "Add a tag (e.g. 'dc2025') to all media that currently have another tag "
        "(e.g. 'dc2025wed0827'). Existing tags are preserved."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--from-tag",
            dest="from_tag",
            default="dc2025wed0827",
            help="Source tag to search for (default: dc2025wed0827).",
        )
        parser.add_argument(
            "--to-tag",
            dest="to_tag",
            default="dc2025",
            help="Tag to add to matching media (default: dc2025).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview changes without modifying the database.",
        )

    def handle(self, *args, **options):
        from_tag: str = options["from_tag"]
        to_tag: str = options["to_tag"]
        dry_run: bool = options["dry_run"]

        # All Media that have the source tag (case-insensitive)
        # IMPORTANT: Tag field is "title", not "name"
        qs = (
            Media.objects.filter(tags__title__iexact=from_tag)
            .distinct()
            .order_by("id")
        )

        total = qs.count()
        if total == 0:
            self.stdout.write(
                self.style.WARNING(f"No Media found with tag '{from_tag}'.")
            )
            return

        self.stdout.write(
            self.style.NOTICE(
                f"Found {total} Media object(s) with tag '{from_tag}'. "
                f"Will add tag '{to_tag}'."
            )
        )
        if dry_run:
            self.stdout.write(
                self.style.WARNING("Running in DRY-RUN mode; no changes will be saved.")
            )

        updated = 0
        skipped_existing = 0

        for idx, media in enumerate(qs.iterator(), start=1):
            tags_manager = media.tags  # ManyToMany manager

            # Already has the target tag?
            if tags_manager.filter(title__iexact=to_tag).exists():
                self.stdout.write(
                    f"[{idx}/{total}] id={media.pk}: already has '{to_tag}', skipping."
                )
                skipped_existing += 1
                continue

            self.stdout.write(
                f"[{idx}/{total}] id={media.pk}: adding tag '{to_tag}'."
            )

            if dry_run:
                continue

            # Use the TagModel + helper so behavior matches importers
            with transaction.atomic():
                added = add_tag_to_media(media, to_tag)
                if not added:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[{idx}/{total}] id={media.pk}: "
                            f"could not create/attach '{to_tag}'."
                        )
                    )
                    continue

            updated += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Updated {updated} Media object(s) "
                f"(from '{from_tag}' -> added '{to_tag}')."
            )
        )
        if skipped_existing:
            self.stdout.write(
                self.style.WARNING(
                    f"Skipped {skipped_existing} already having '{to_tag}'."
                )
            )

        # --- Rebuild media_count for the destination tag so the Tags overview is correct ---
        if not dry_run:
            tag_obj = TagModel._base_manager.filter(title__iexact=to_tag).first()
            if tag_obj:
                real_count = (
                    Media.objects.filter(tags__title__iexact=to_tag)
                    .distinct()
                    .count()
                )
                old_count = tag_obj.media_count
                tag_obj.media_count = real_count
                tag_obj.save(update_fields=["media_count"])
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Updated media_count for tag '{tag_obj.title}': "
                        f"{old_count} → {real_count}"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"Tag '{to_tag}' not found when trying to update media_count."
                    )
                )

        self.stdout.write(self.style.SUCCESS("bulk_add_tag complete."))

