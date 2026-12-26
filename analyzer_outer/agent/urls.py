from django.urls import path
from .views import (RepoIngestView, RepoDetailView, RepoAskView,
                    PRSyncView, PRListView, PRSummarizeView,
                    GitHubReposView, ui)

urlpatterns = [
    path("", ui),
    path("repos/", RepoIngestView.as_view()),
    path("repos/<int:pk>/", RepoDetailView.as_view()),
    path("repos/<int:pk>/ask/", RepoAskView.as_view()),
    path("repos/<int:pk>/prs/sync/", PRSyncView.as_view()),
    path("repos/<int:pk>/prs/", PRListView.as_view()),
    path("prs/<int:pk>/summarize/", PRSummarizeView.as_view()),
    path("github/repos/", GitHubReposView.as_view()),
]