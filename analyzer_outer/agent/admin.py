from django.contrib import admin
from .models import Repo, CodeChunk
# Register your models here.


admin.site.register(Repo)
admin.site.register(CodeChunk)