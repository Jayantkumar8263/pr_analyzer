from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render
from .models import Repo, CodeChunk
from .services.github_fetch import parse_repo_url, download_repo_files
from .services.chunker import chunk_file
from .services.retriever import search_chunks
from .services.qa import answer_question
from django.utils import timezone
from agent.models import Repo, CodeChunk, PullRequest
from .services.github_client import list_open_prs, get_pr_files, list_repos
from .services.pr_summary import summarize_pr
from .services.qa import answer_question, embed_texts

class RepoIngestView(APIView):
    def post(self, request):
        url = request.data.get("url", "")
        try:
            owner, name = parse_repo_url(url)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        repo = Repo.objects.filter(owner=owner, name=name).order_by("-id").first()
        if repo and repo.status == Repo.Status.READY:
            return Response({"id": repo.id, "status": repo.status, "files": repo.file_count,
                             "chunks": repo.chunk_count, "error": repo.error, "cached": True})
        if repo is None:
            repo = Repo.objects.create(url=url, owner=owner, name=name)

        repo.url = url
        repo.status = Repo.Status.PENDING
        repo.error = ""
        repo.save()
        repo.chunks.all().delete()

        try:
            files = download_repo_files(owner, name)
            chunks = []
            for path, text in files:
                for c in chunk_file(path, text):
                    chunks.append(CodeChunk(repo=repo, **c))

            vectors = embed_texts([c.content for c in chunks])
            for c, v in zip(chunks, vectors):
                c.embedding = v

            CodeChunk.objects.bulk_create(chunks, batch_size=500)
            repo.file_count, repo.chunk_count = len(files), len(chunks)
            repo.status = Repo.Status.READY
        except Exception as e:
            repo.status = Repo.Status.FAILED
            repo.error = str(e)
        repo.save()

        return Response({"id": repo.id, "status": repo.status, "files": repo.file_count,
                         "chunks": repo.chunk_count, "error": repo.error, "cached": False})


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

        sources = [{"path": c.path, "start_line": c.start_line,
                    "end_line": c.end_line, "symbol": c.symbol} for c in chunks]
        return Response({"answer": answer, "sources": sources})
    


class PRSyncView(APIView):
    def post(self, request, pk):
        try:
            repo = Repo.objects.get(pk=pk)
        except Repo.DoesNotExist:
            return Response({"error": "repo nahi mili"}, status=404)
        try:
            prs = list_open_prs(repo.owner, repo.name)
        except ValueError as e:
            return Response({"error": str(e)}, status=400)
        except Exception as e:
            return Response({"error": f"GitHub error: {e}"}, status=502)

        numbers = []
        for p in prs:
            numbers.append(p["number"])
            PullRequest.objects.update_or_create(
                repo=repo, number=p["number"],
                defaults={"title": p["title"], "author": (p.get("user") or {}).get("login", ""),
                          "body": p.get("body") or "", "html_url": p["html_url"], "state": "open"},
            )
        PullRequest.objects.filter(repo=repo, state="open").exclude(number__in=numbers).update(state="closed")
        return Response({"synced": len(numbers), "numbers": numbers})


class PRListView(APIView):
    def get(self, request, pk):
        prs = PullRequest.objects.filter(repo_id=pk, state="open").order_by("-number")
        return Response([
            {"id": p.id, "number": p.number, "title": p.title, "author": p.author,
             "url": p.html_url, "has_summary": bool(p.summary)} for p in prs
        ])


class PRSummarizeView(APIView):
    def post(self, request, pk):
        try:
            pr = PullRequest.objects.select_related("repo").get(pk=pk)
        except PullRequest.DoesNotExist:
            return Response({"error": "PR nahi mila"}, status=404)
        repo = pr.repo
        try:
            files = get_pr_files(repo.owner, repo.name, pr.number)
            pr.changed_files = len(files)
            pr.additions = sum(f.get("additions", 0) for f in files)
            pr.deletions = sum(f.get("deletions", 0) for f in files)
            pr.summary = summarize_pr(pr, files)
            pr.summarized_at = timezone.now()
            pr.save()
        except Exception as e:
            return Response({"error": f"summary fail: {e}"}, status=502)
        return Response({"id": pr.id, "number": pr.number, "title": pr.title,
                         "changed_files": pr.changed_files, "additions": pr.additions,
                         "deletions": pr.deletions, "summary": pr.summary})



class GitHubReposView(APIView):
    def get(self, request):
        try:
            repos = list_repos()
        except ValueError as e:
            return Response({"error": str(e)}, status=400)
        except Exception as e:
            return Response({"error": f"GitHub error: {e}"}, status=502)

        return Response([
            {
                "full_name": r["full_name"],
                "private": r["private"],
                "description": r.get("description") or "",
                "url": r["html_url"],
                "default_branch": r.get("default_branch", ""),
                "updated_at": r.get("updated_at", ""),
            }
            for r in repos
        ])
        
def ui(request):
    return render(request, "agent/index.html")