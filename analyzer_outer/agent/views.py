from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Repo, CodeChunk
from .services.github_fetch import parse_repo_url, download_repo_files
from .services.chunker import chunk_file
from .services.retriever import search_chunks
from .services.qa import answer_question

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
        
        
        
class RepoAskView(APIView):
    def post(self, request, pk):
        question = request.data.get("question", "").strip()
        if not question:
            return Response({"error": "question do"}, status=400)
        try:
            repo = Repo.objects.get(pk=pk, status=Repo.Status.Ready)
        except Repo.DoesNotExist:
            return Response({"error": "repo ready nahi hai ya mili nahi"}, status=404)

        chunks = search_chunks(repo.id, question, exclude=(repo.name, repo.owner))
        if not chunks:
            return Response({"answer": "Is sawaal se related code nahi mila.", "sources": []})
        try:
            answer = answer_question(question, chunks)
        except Exception as e:
            return Response({"error": f"LLM error: {e}"}, status=502)

        sources = [{"path": c.path, "start_line": c.start_line, "end_line": c.end_line}
                   for c in chunks]
        return Response({"answer": answer, "sources": sources})