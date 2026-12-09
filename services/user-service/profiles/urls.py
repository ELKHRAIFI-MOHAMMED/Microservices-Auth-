from django.urls import path
from .views import MyProfileView, UserListView

urlpatterns = [
    path("api/users/me/", MyProfileView.as_view()),
    path("api/users/", UserListView.as_view()),
]
