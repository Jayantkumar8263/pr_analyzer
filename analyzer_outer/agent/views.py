from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Repo, CodeChunk
from .services.github_fetch import parse_repo_url, download_repo_files
from .services.chunker import chunk_file


class RepoIngestView(APIView):
    def post(self, request):
        url = request.data.get("url", "")
        try:
            owner, name = parse_repo_url(url)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        repo = Repo.objects.create(url=url, owner=owner, name=name)
        try:
            files = download_repo_files(owner, name)
            chunks = []
            for path, text in files:
                for c in chunk_file(path, text):
                    chunks.append(CodeChunk(repo=repo, **c))
            CodeChunk.objects.bulk_create(chunks, batch_size=500)
            repo.file_count, repo.chunk_count = len(files), len(chunks)
            repo.status = Repo.Status.Ready
        except Exception as e:
            repo.status = Repo.Status.Failed
            repo.error = str(e)
        repo.save()
        return Response({"id": repo.id, "status": repo.status, "files": repo.file_count,
                         "chunks": repo.chunk_count, "error": repo.error})


class RepoDetailView(APIView):
    def get(self, request, pk):
        try:
            repo = Repo.objects.get(pk=pk)
        except Repo.DoesNotExist:
            return Response({"error": "not found"}, status=404)
        return Response({"id": repo.id, "repo": str(repo), "status": repo.status,
                         "files": repo.file_count, "chunks": repo.chunk_count,
                         "error": repo.error})