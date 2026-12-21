from django.urls import path

from . import auth, views

urlpatterns = [
    path("", views.index),
    path("api/board", views.board),
    path("api/subjects", views.create),
    path("api/subjects/<int:pk>", views.detail),
    path("api/logout", views.logout),
    path("auth/<str:provider>", auth.oauth),
    path("auth/<str:provider>/callback", auth.oauth, {"callback": True}),
]
