from django.shortcuts import render

def appPage(request):
	 return render(request, "app_page.html")
