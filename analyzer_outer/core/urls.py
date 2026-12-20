from django.urls import path
from .views import RepositoryListView, PullRequestListView, AnalysisListview

urlpatterns = [
    path("repositories/", RepositoryListView.as_view(), name="repository-list"),
    
    path("pull-requests/<int:repo_id>/", PullRequestListView.as_view(), name="pull-request-list"),
    
    path("analyses/", AnalysisListview.as_view(), name="analysis-list"),
]