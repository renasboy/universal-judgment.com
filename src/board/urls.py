from django.urls import path

from . import auth, views

urlpatterns = [
    path("", views.index),
    path("profile/<int:pk>/<slug:slug>", views.profile_page),
    path("sitemap.xml", views.sitemap),
    path("api/board", views.board),
    path("api/subjects", views.create),
    path("api/subjects/<int:pk>", views.detail),
    path("api/unpublish", views.unpublish),
    path("api/logout", views.logout),
    path("auth/<str:provider>", auth.oauth),
    path("auth/<str:provider>/callback", auth.oauth, {"callback": True}),
]
