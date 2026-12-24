from django.shortcuts import render
from .models import Repository, Analysis, PullRequest
from .serializers import RepositorySerializer, AnalysisSerializer, PullRequestSerializer
from rest_framework import generics, permissions
# Create your views here.

class RepositoryListView(generics.ListAPIView):#This class is made to to collect the data from the database, generics provides the ready-made classes like Listapiview which is used to retrive multiple objects from the database and return them as a JSON response,RepositoryListView inherits the functionality of DRF's ListCreateAPIView.It automatically knows how to handle, GET requests (list records), POST requests (create records).
    serializer_class = RepositorySerializer    # When you receive or return repository data, use RepositorySerializer
    permission_classes = [permissions.IsAuthenticated]
    # it ensures that only authenticated users can access this view. If a user is not logged in, they will receive a 403 Forbidden response.
    
    def get_queryset(self):# A queryset is the collection of database records returned by a Django ORM query(ye ek python extention hai jo database me data delete, update,retrive, and create karta hai), 
        return Repository.objects.filter(owner=self.request.user)# this line will find those useres those who are logged in and will return the repositories that belong to the logged-in user.
    
    def create(self, serializer):# this method is called when a POST request is made to create a new repository. It takes the serializer as an argument, which contains the validated data from the request,isme self refers to the current instance of RepositoryListView, serializer
        serializer.save(owner = self.request.user)
        # here (self.request.user)- gets the loggeg in user, serializer- contains the validated repository data from the request, and save()- saves the new repository instance to the database with the owner set to the logged-in user.
        

class PullRequestListView(generics.ListAPIView):# ye class pullrequest ke data ko db me store karne ke liye banaya gaya hai. 
    serializer_class = PullRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PullRequest.objects.filter(repository__owner=self.request.user,repository_id=self.kwargs["repo_id"])
    #it will return the pull requests that belong to the repositories owned by the logged-in user and match the specified repository ID from the URL parameters, self.kwargs is liye use kar rahe hai taki hum URL parameters me se repo_id ko access kar sake.
    
class AnalysisListview(generics.ListAPIView):
    serializer_class = AnalysisSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Analysis.objects.filter(pull_request__repository__owner = self.request.user)
    
    
    
