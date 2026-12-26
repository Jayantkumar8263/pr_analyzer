from django.db import models

# Create your models here.


class Repo(models.Model):# we are creating a model for the repo which will be used to store the repo details in the database
    class Status(models.TextChoices): # for showind the status of the repo in the database we are using TextChoices which will be used to show the status of the repo in the database
        PENDING = "pending", "Pending"
        Ready = "ready", "Ready"
        Failed = "failed", "Failed"
        
    url = models.URLField()
    owner = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    error = models.TextField(blank=True)
    file_count = models.IntegerField(default=0)
    chunk_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.owner}/{self.name}"
    
class CodeChunk(models.Model):
    repo = models.ForeignKey(Repo, on_delete=models.CASCADE, related_name="chunks")# ye foreign key code chunk ko repo se link kar raha hai jisse hum repo ke chunks ko access kar sakte hai.
    path = models.CharField(max_length=500)
    start_line = models.IntegerField()
    end_line = models.IntegerField()
    content = models.TextField()
    symbol = models.CharField(max_length= 300, blank= True, default="")
    embedding = models.JSONField(null=True)
    
    def __str__(self):
        return f"{self.path}:{self.straight_line}-{self.end_line}"
    

class PullRequest(models.Model):
    repo = models.ForeignKey(Repo, on_delete=models.CASCADE, related_name="agent_prs")
    number = models.IntegerField()
    title = models.CharField(max_length=500)
    author = models.CharField(max_length=100, blank=True)
    body = models.TextField(blank=True)
    html_url = models.URLField(blank=True)
    state = models.CharField(max_length=10, default="open")
    changed_files = models.IntegerField(default=0)
    additions = models.IntegerField(default=0)
    deletions = models.IntegerField(default=0)
    summary = models.TextField(blank=True)
    summarized_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["repo", "number"], name="uniq_repo_pr")]

    def __str__(self):
        return f"{self.repo} #{self.number}"