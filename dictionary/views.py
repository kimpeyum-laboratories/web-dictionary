from django.shortcuts import render
from django.views.decorators.http import require_GET

# Create your views here.


@require_GET
def index(request):
    return render(request, "dictionary/index.html")


@require_GET
def entry(request, id):
    pass


@require_GET
def search(request, id):
    pass
