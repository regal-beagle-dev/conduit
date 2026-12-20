from django.contrib.admin.apps import AdminConfig


class ArcadeAdminConfig(AdminConfig):
    default_site = "conduit.core.admin.arcade_admin_site.ArcadeAdminSite"
