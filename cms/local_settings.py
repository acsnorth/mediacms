FRONTEND_HOST='http://yourdomainhere.com'
SITE_ID = 1
PORTAL_NAME='Your MediaCMS'
SSL_FRONTEND_HOST = FRONTEND_HOST.replace('http', 'https')
SECRET_KEY='I4jMdqAZLWIOaeUvdIfTvJU2Zm3Gwq8PvIR1BpM7IThH0Tn7sd8' # Replace with some random string
LOCAL_INSTALL = True
PORTAL_DESCRIPTION = ""
TIME_ZONE = "America/New_York"
CELERY_TIME_ZONE = TIME_ZONE
REGISTER_ALLOWED = False
USERS_CAN_SELF_REGISTER = False
GLOBAL_LOGIN_REQUIRED = True
CAN_ADD_MEDIA = 'advancedUser'
PORTAL_WORKFLOW = 'public'
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
GENERATE_SITEMAP = False
ALLOW_ANONYMOUS_USER_LISTING = False
DO_NOT_TRANSCODE_VIDEO = False

MEDIA_INGEST_SOURCE_ROOT='/mnt/nas/ingest' #replace with a permanently available location to bulk import from

# Email backend
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# SMTP settings
EMAIL_HOST = "mail.test.com"          # Replace with your provider’s SMTP host
EMAIL_PORT = 465                       # 465 for SSL, 587 for TLS
EMAIL_HOST_USER = "mediacms@test.com"
EMAIL_HOST_PASSWORD = "vJU2Zm3GwqPvIR1Bp"
EMAIL_USE_TLS = False                   # Use True for TLS, False if using SSL
EMAIL_USE_SSL = True                  # Use True only if port 465 and SSL required

# Default 'from' address for MediaCMS system emails
DEFAULT_FROM_EMAIL = "MediaCMS <mediacms@test.com>" # Replace with your email address

SERVER_EMAIL = DEFAULT_FROM_EMAIL
ADMIN_EMAIL_LIST = ["admin@test.com"] # Replace with your administrator emails

USERS_NOTIFICATIONS = {
    "MEDIA_ADDED": False,  # in use
    "MEDIA_ENCODED": False,  # not implemented
    "MEDIA_REPORTED": True,  # in use
}

ADMINS_NOTIFICATIONS = {
    "NEW_USER": True,  # in use
    "MEDIA_ADDED": False,  # in use
    "MEDIA_ENCODED": False,  # not implemented
    "MEDIA_REPORTED": True,  # in use
}

from .settings import INSTALLED_APPS

INSTALLED_APPS = list(INSTALLED_APPS) + [
    "dcsmhub_tags.apps.DcsmhubTagsConfig",
]
