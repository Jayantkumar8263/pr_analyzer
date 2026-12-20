from rest_framework import serializers
from .models import Repository, PullRequest, Analysis

class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = [
            'id',
            'name',
            'full_name',
            'default_branch',
            'index_status',
            'indexed_at',
        ]
        
class PullRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PullRequest
        fields = [
            'id',
            'number',
            'title',
            'author',
            'status',
            'created_at',
            'additions',
            'deletions',
            'changed_files',
        ]
        
class AnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = Analysis
        fields = [
            'id',
            'status',
            'risk_score',
            'created_at',
            'result_jason',
            'summary',
            'model_name',
            'error_message',
            'completed_at',
        ]


# we are not creating serializers for codeChunk model because CodeChunk abhi internal data hai, frontend ko directly dikhane ke liye nahi hai.

# Serializer ka kaam hai model ko JSON mein badalna, taaki API se bheja ja sake. Humne wohi models ke serializers banaye jo frontend actually use karega: Repository, PullRequest, aur Analysis.