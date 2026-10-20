from django.urls import path
from .views import DebugQueryView

urlpatterns = [
    path("query/", DebugQueryView.as_view(), name="debug_query"),
]