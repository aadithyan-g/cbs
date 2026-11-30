from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Book CRUD
    path('books/', views.book_list, name='book_list'),
    path('books/add/', views.book_add, name='book_add'),
    path('books/<int:pk>/', views.book_detail, name='book_detail'),
    path('books/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:pk>/delete/', views.book_delete, name='book_delete'),
    path('books/<int:pk>/request/', views.request_book, name='request_book'),

    # User pages
    path('my-books/', views.my_books, name='my_books'),
    path('my-requests/', views.my_requests, name='my_requests'),

    # Admin Dashboard
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/users/', views.admin_users, name='admin_users'),
    path('admin-dashboard/users/<int:pk>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin-dashboard/books/', views.admin_books, name='admin_books'),
    path('admin-dashboard/requests/', views.admin_requests, name='admin_requests'),
    path('admin-dashboard/requests/<int:pk>/approve/', views.approve_request, name='approve_request'),
    path('admin-dashboard/requests/<int:pk>/reject/', views.reject_request, name='reject_request'),
]
