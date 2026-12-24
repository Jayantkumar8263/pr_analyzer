from django.contrib import admin
from .models import Repository, PullRequest, codeChunk, Analysis
# Register your models here.

@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "owner", "index_status", "indexed_at")
    list_filter = ("index_status",)
    search_fields = ("full_name",)
    
@admin.register(PullRequest)
class PullrequestAdmin(admin.ModelAdmin):
    list_display = ("repository", "number", "title", "author", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("title", "author")
    
@admin.register(codeChunk)
class codeChunkAdmin(admin.ModelAdmin):
    list_display = ("repository", "file_path", "symbol_name", "start_line", "end_line")
    search_fields = ("file_path", "symbol_name")
    
@ admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = ("pull_request", "status", "risk_score", "created_at")
    list_filter = ("status",)