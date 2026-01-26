# dcsmhub_tags/utils.py

from files.models import Tag, Media
from django.conf import settings
import os

def generate_tag_thumbnail(tag: Tag) -> bool:
    """
    Generates a small thumbnail file for the tag, based on the most-viewed
    public media item for that tag.

    Returns True if a thumbnail was created.
    """

    # If tag already has a listings_thumbnail, nothing to do
    if tag.listings_thumbnail:
        return False

    # Find a candidate media item
    media = (
        Media.objects.filter(tags=tag, state="public", is_reviewed=True)
        .order_by("-views")
        .first()
    )
    if not media:
        return False

    # Use the media's existing thumbnail file
    thumb_url = media.thumbnail_url
    if not thumb_url:
        return False

    # In MediaCMS, thumbnail_url is a path relative to MEDIA_URL
    # Strip MEDIA_URL to get the relative path
    prefix = settings.MEDIA_URL
    if thumb_url.startswith(prefix):
        relpath = thumb_url[len(prefix):]
    else:
        relpath = thumb_url

    # Store it directly
    tag.listings_thumbnail = relpath
    tag.save(update_fields=["listings_thumbnail"])

    return True

