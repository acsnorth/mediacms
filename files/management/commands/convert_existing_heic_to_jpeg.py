import io
import os
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from PIL import Image, ImageOps

from files.models.media import Media  # adjust if your Media model lives elsewhere

# HEIC/HEIF support for Pillow
try:
    import pillow_heif  # type: ignore
    pillow_heif.register_heif_opener()
except Exception:
    pillow_heif = None


HEIC_EXTS = {".heic", ".heif"}


class Command(BaseCommand):
    help = (
        "Convert existing HEIC/HEIF originals to max-quality JPEG and "
        "replace the original file on each Media instance."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Do not write any changes; just report what would be done.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Limit the number of Media objects to process.",
        )

    def handle(self, *args, **options):
        dry_run: bool = options["dry_run"]
        limit: int | None = options["limit"]

        # We assume the main file field is called 'media_file'
        file_field_name = "media_file"

        qs = Media.objects.filter(
            **{f"{file_field_name}__iregex": r".*\.(heic|heif)$"}
        ).order_by("id")

        total = qs.count()
        if limit is not None and limit < total:
            qs = qs[:limit]
            total = limit

        if total == 0:
            self.stdout.write(self.style.WARNING("No HEIC/HEIF originals found."))
            return

        if pillow_heif is None:
            raise CommandError(
                "pillow-heif is not available; cannot decode HEIC/HEIF. "
                "Install it in your virtualenv (e.g. pip install pillow-heif)."
            )

        self.stdout.write(
            self.style.NOTICE(
                f"Found {total} Media object(s) with HEIC/HEIF originals."
            )
        )
        if dry_run:
            self.stdout.write(self.style.WARNING("Running in DRY-RUN mode."))

        processed = 0
        skipped_missing = 0
        failed = 0

        for idx, media in enumerate(qs.iterator(), start=1):
            file_field = getattr(media, file_field_name, None)
            if not file_field or not getattr(file_field, "name", ""):
                self.stdout.write(
                    self.style.WARNING(f"[{idx}/{total}] Media id={media.pk}: no file, skipping")
                )
                skipped_missing += 1
                continue

            old_name = file_field.name
            old_path = getattr(file_field, "path", None)

            ext = Path(old_name).suffix.lower()
            if ext not in HEIC_EXTS:
                # Shouldn't happen due to the queryset filter, but be defensive.
                self.stdout.write(
                    self.style.WARNING(
                        f"[{idx}/{total}] Media id={media.pk}: file '{old_name}' is not HEIC/HEIF, skipping"
                    )
                )
                skipped_missing += 1
                continue

            if not old_path or not os.path.exists(old_path):
                self.stdout.write(
                    self.style.WARNING(
                        f"[{idx}/{total}] Media id={media.pk}: missing source file '{old_name}', skipping"
                    )
                )
                skipped_missing += 1
                continue

            self.stdout.write(
                self.style.NOTICE(
                    f"[{idx}/{total}] Converting id={media.pk} {old_name} → JPEG"
                )
            )

            if dry_run:
                # Don't touch files or DB in dry-run.
                continue

            try:
                jpeg_bytes, jpeg_name = self.convert_heic_file_to_jpeg(
                    src_path=Path(old_path),
                    original_name=Path(old_name).name,
                )
            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"[{idx}/{total}] Media id={media.pk}: HEIC→JPEG conversion failed: {exc}"
                    )
                )
                failed += 1
                continue

            # Replace the file field via Django's storage (atomic per-object)
            try:
                with transaction.atomic():
                    # Save new JPEG into the FileField
                    content = ContentFile(jpeg_bytes)
                    file_field.save(jpeg_name, content, save=False)

                    # Persist model changes
                    media.save(update_fields=[file_field_name])

                    # Delete old HEIC file from storage (best-effort)
                    storage = file_field.storage
                    try:
                        if old_name and storage.exists(old_name):
                            storage.delete(old_name)
                    except Exception as del_exc:
                        # Log but don't abort the transaction; we've already switched to JPEG.
                        self.stderr.write(
                            self.style.WARNING(
                                f"[{idx}/{total}] Media id={media.pk}: "
                                f"could not delete old HEIC '{old_name}': {del_exc}"
                            )
                        )

                processed += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"[{idx}/{total}] OK: id={media.pk} now uses '{file_field.name}'"
                    )
                )

            except Exception as exc:
                failed += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"[{idx}/{total}] Media id={media.pk}: failed to update model: {exc}"
                    )
                )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Done. Processed: {processed}"))
        if skipped_missing:
            self.stdout.write(
                self.style.WARNING(f"Skipped (missing/non-HEIC): {skipped_missing}")
            )
        if failed:
            self.stdout.write(self.style.ERROR(f"Failed: {failed}"))

    # --- helper methods ----------------------------------------------------

    def convert_heic_file_to_jpeg(self, src_path: Path, original_name: str) -> tuple[bytes, str]:
        """
        Convert a HEIC/HEIF image to max-quality JPEG.

        Returns (jpeg_bytes, jpeg_filename_for_field).
        """
        # We'll keep a similar basename but with .jpg
        stem = Path(original_name).stem
        jpeg_name = f"{stem}.jpg"

        # Open via Pillow (pillow-heif registered as opener)
        with Image.open(src_path) as im:
            # Honor EXIF orientation
            im = ImageOps.exif_transpose(im)

            # Ensure RGB for JPEG
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")

            # Preserve EXIF and ICC where possible
            exif_bytes = None
            try:
                exif_data = im.getexif()
                exif_bytes = exif_data.tobytes() if exif_data else None
            except Exception:
                exif_bytes = None

            icc = im.info.get("icc_profile")

            # Encode JPEG at max quality in memory
            buf = io.BytesIO()
            save_kwargs: dict = dict(
                format="JPEG",
                quality=100,      # max quality as requested
                optimize=True,
                progressive=True,
            )
            if exif_bytes:
                save_kwargs["exif"] = exif_bytes
            if icc:
                save_kwargs["icc_profile"] = icc

            im.save(buf, **save_kwargs)
            buf.seek(0)
            jpeg_bytes = buf.read()

        return jpeg_bytes, jpeg_name

