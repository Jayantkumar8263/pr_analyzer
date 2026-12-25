from django.urls import path
from .views import RepoIngestView, RepoDetailView, RepoAskView

urlpatterns = [
    path("repos/", RepoIngestView.as_view()),
    path("repos/<int:pk>/", RepoDetailView.as_view()),
    path("repos/<int:pk>/ask/", RepoAskView.as_view()),
]