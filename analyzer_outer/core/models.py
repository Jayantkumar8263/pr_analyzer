from django.db import models
from django.conf import settings
from pgvector.django import VectorField
# Create your models here.

class Repository(models.Model):# Ye model batata hai ki user ne kaunsa GitHub repository connect kiya hai.
    class IndexStatus(models.TextChoices):# this class is created to define the status of the repository indexing process
        PENDING = "pending", "Pending"
        INDEXING = "indexing", "Indexing"# indexing matlab repo me data ko process karna aur usko search ke liye ready karna
        INDEXED = "ready", "Ready"
        FAILED = "failed", "Failed"
        
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="repositories")
    name = models.CharField(max_length=255)
    full_name = models.CharField(max_length=500, unique=True)
    installation_id = models.BigIntegerField()
    default_branch = models.CharField(max_length=255, default="main")
    index_status = models.CharField(
        max_length=20,
        choices=IndexStatus.choices,
        default=IndexStatus.PENDING,
    )
    indexed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta: # ye class hum additional information add karne ke liye use kar rahe hai jaise ki unique_together aur ordering.
        unique_together = ("owner", "full_name")
        ordering = ["-created_at"]
        
    def __str__(self):# ye method hume user ka naam admin panel me dikhane me help karta hai.
        return self.full_name
    
    
class PullRequest(models.Model): # Ye model GitHub se aaye pull request ka metadata store karta hai
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        MERGED = "merged", "Merged"
        
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="pull_requests")
    number = models.IntegerField()
    title = models.CharField(max_length=500)
    author = models.CharField(max_length=255)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    merged_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_merged = models.BooleanField(default=False)
    is_closed = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)

    class Meta:
        unique_together = ("repository", "number")
        ordering = ["-created_at"]
        
    def __str__(self):
        return f"{self.repository.full_name} - PR #{self.number}"
    

class codeChunk(models.Model): # Ye model repository ke code ko chhote chunks mein todkar store karta hai, saath mein uska embedding bhi.
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="code_chunks")# models.cascade ka kaam hai ki agar repository delete ho jaye to uske saare code chunks bhi delete ho jaye.
    file_path = models.CharField(max_length = 1024)# it tells ki chunks kis file se aya hai.
    symbol_name = models.CharField(max_length = 255)# Ye function ya class ka naam store karta hai
    start_line = models.IntegerField()
    end_line = models.IntegerField()
    content = models.TextField()
    embedding = VectorField(dimensions=1536)#Ye chunk ka mathematical fingerprint store karta hai, Similar code dhoondhne ke liye. PR ke change ka embedding banega, phir database mein sabse close embeddings search honge.
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=["repository", "file_path"]),
        ]
        
    def __str__(self):
        return f"{self.file_path}:{self.start_line}-{self.end_line}"
    
    
class Analysis(models.Model):
# ye class pure stored meta data ko analyze karne ke liye hai, jaise ki PR ke changes and code chunks ka analysis.
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
    pull_request = models.ForeignKey(PullRequest, on_delete=models.CASCADE, related_name="analyses")
    status = models.CharField(max_length=20,choices=Status.choices, default=Status.PENDING)
    summary = models.TextField(blank=True)
    risk_score = models.PositiveSmallIntegerField(default=0)#
    result_json = models.JSONField(default=dict, blank=True)#AI ka poora structured result yahan save hota hai: risks, missing tests, checklist, citations.
    model_name = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)#
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ["-created_at"]
        
    def __str__(self):
        return f"Analysis for PR #{self.pull_request.number}"