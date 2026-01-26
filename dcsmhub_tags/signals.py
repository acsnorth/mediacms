# dcsmhub_tags/signals.py

from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from files.models import Media, Tag
from .utils import generate_tag_thumbnail

_pending_clear = {}

def recalc_tag_media(tag_ids):
    if not tag_ids:
        return
    for tag in Tag.objects.filter(id__in=tag_ids):
        # Update cached media_count
        tag.update_tag_media()

        # Generate a thumbnail if missing
        generate_tag_thumbnail(tag)


@receiver(m2m_changed, sender=Media.tags.through)
def media_tags_changed(sender, instance, action, reverse, model, pk_set, **kwargs):
    global _pending_clear

    if action in ("post_add", "post_remove"):
        tag_ids = pk_set or set()
        recalc_tag_media(tag_ids)
        return

    if action == "pre_clear":
        _pending_clear[instance.pk] = list(
            instance.tags.values_list("id", flat=True)
        )
        return

    if action == "post_clear":
        tag_ids = _pending_clear.pop(instance.pk, [])
        recalc_tag_media(tag_ids)
        return

