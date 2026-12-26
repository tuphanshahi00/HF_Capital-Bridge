from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("api/v1/campaigns/", include("apps.campaigns.urls")),
    path("api/v1/finance/", include("apps.finance.urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/community/", include("apps.community.urls")),
    path("api/v1/fulfilment/", include("apps.fulfilment.urls")),
    path("api/v1/admin/", include("apps.adminops.urls")),
    path("api/v1/messages/", include("apps.messaging.urls")),
    path("api/v1/cms/", include("apps.cms.urls")),
]
