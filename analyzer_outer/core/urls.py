from django.urls import path
from .views import (RepositoryListView,PullRequestListView,AnalysisListview)

urlpatterns = [
    path("repos/", RepositoryListView.as_view(), name="repo-list"),
    path("repos/<int:repo_id>/prs/", PullRequestListView.as_view(), name="pr-list"),
    path("analyses/", AnalysisListview.as_view(), name="analysis-list"),
]