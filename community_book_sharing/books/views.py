from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.db.models import Q
from .models import Book, BorrowRequest, UserProfile
from .forms import RegisterForm, BookForm


def is_admin(user):
    return user.is_staff


# ===================== Authentication =====================

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user, address=form.cleaned_data['address'])
            login(request, user)
            messages.success(request, 'Registration successful! Welcome!')
            return redirect('book_list')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('book_list')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# ===================== Book CRUD =====================

@login_required
def book_list(request):
    query = request.GET.get('q', '')
    if query:
        books = Book.objects.filter(
            Q(name__icontains=query) |
            Q(author__icontains=query) |
            Q(category__icontains=query)
        )
    else:
        books = Book.objects.all().order_by('-created_at')
    return render(request, 'book_list.html', {'books': books, 'query': query})


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    # Check if user already has a pending request for this book
    has_pending = BorrowRequest.objects.filter(
        book=book, requester=request.user, status='pending'
    ).exists()
    return render(request, 'book_detail.html', {'book': book, 'has_pending': has_pending})


@login_required
def book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            # Send confirmation email to owner
            send_mail(
                'Book Added Successfully',
                f'Your book "{book.name}" has been added to the Community Book Sharing system.',
                'noreply@booksharing.com',
                [book.owner_email],
                fail_silently=True,
            )
            messages.success(request, 'Book added successfully!')
            return redirect('book_list')
    else:
        form = BookForm()
    return render(request, 'book_form.html', {'form': form, 'title': 'Add Book'})


@login_required
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    # Only owner or admin can edit
    if book.owner != request.user and not request.user.is_staff:
        messages.error(request, 'You can only edit your own books.')
        return redirect('book_list')
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            # Send update email to owner
            send_mail(
                'Book Updated',
                f'Your book "{book.name}" has been updated successfully.',
                'noreply@booksharing.com',
                [book.owner_email],
                fail_silently=True,
            )
            messages.success(request, 'Book updated successfully!')
            return redirect('book_detail', pk=book.pk)
    else:
        form = BookForm(instance=book)
    return render(request, 'book_form.html', {'form': form, 'title': 'Edit Book'})


@login_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    # Only owner or admin can delete
    if book.owner != request.user and not request.user.is_staff:
        messages.error(request, 'You can only delete your own books.')
        return redirect('book_list')
    if request.method == 'POST':
        book.delete()
        messages.success(request, 'Book deleted successfully!')
        return redirect('book_list')
    return render(request, 'book_confirm_delete.html', {'book': book})


# ===================== Borrow Request =====================

@login_required
def request_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.availability != 'available':
        messages.error(request, 'This book is not available for borrowing.')
        return redirect('book_detail', pk=pk)
    if book.owner == request.user:
        messages.error(request, 'You cannot request your own book.')
        return redirect('book_detail', pk=pk)
    # Check for existing pending request
    existing = BorrowRequest.objects.filter(
        book=book, requester=request.user, status='pending'
    ).exists()
    if existing:
        messages.error(request, 'You already have a pending request for this book.')
        return redirect('book_detail', pk=pk)
    # Create the borrow request
    BorrowRequest.objects.create(
        book=book,
        requester=request.user,
        owner=book.owner,
    )
    # Send notification email to book owner
    send_mail(
        'New Borrow Request',
        f'{request.user.username} has requested to borrow your book "{book.name}".',
        'noreply@booksharing.com',
        [book.owner_email],
        fail_silently=True,
    )
    messages.success(request, 'Borrow request sent successfully!')
    return redirect('book_detail', pk=pk)


@login_required
def my_books(request):
    books = Book.objects.filter(owner=request.user).order_by('-created_at')
    return render(request, 'my_books.html', {'books': books})


@login_required
def my_requests(request):
    requests_list = BorrowRequest.objects.filter(requester=request.user).order_by('-request_date')
    incoming_requests = BorrowRequest.objects.filter(owner=request.user).order_by('-request_date')
    return render(request, 'my_requests.html', {
        'requests': requests_list,
        'incoming_requests': incoming_requests,
    })


# ===================== Admin Dashboard =====================

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    context = {
        'total_users': User.objects.count(),
        'total_books': Book.objects.count(),
        'available_books': Book.objects.filter(availability='available').count(),
        'borrowed_books': Book.objects.filter(availability='borrowed').count(),
        'pending_requests': BorrowRequest.objects.filter(status='pending').count(),
        'approved_requests': BorrowRequest.objects.filter(status='approved').count(),
        'rejected_requests': BorrowRequest.objects.filter(status='rejected').count(),
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def admin_users(request):
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'admin_users.html', {'users': users})


@login_required
@user_passes_test(is_admin)
def admin_delete_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user.delete()
        messages.success(request, 'User deleted successfully.')
    return redirect('admin_users')


@login_required
@user_passes_test(is_admin)
def admin_books(request):
    books = Book.objects.all().order_by('-created_at')
    return render(request, 'admin_books.html', {'books': books})


@login_required
@user_passes_test(is_admin)
def admin_requests(request):
    requests_list = BorrowRequest.objects.all().order_by('-request_date')
    return render(request, 'admin_requests.html', {'requests': requests_list})


@login_required
def approve_request(request, pk):
    borrow_request = get_object_or_404(BorrowRequest, pk=pk)
    if not (request.user.is_staff or borrow_request.owner == request.user):
        messages.error(request, 'You do not have permission to approve this request.')
        return redirect('my_requests')
    borrow_request.status = 'approved'
    borrow_request.save()
    # Mark book as borrowed
    book = borrow_request.book
    book.availability = 'borrowed'
    book.save()
    # Send approval email to requester
    owner_address = getattr(getattr(borrow_request.owner, 'profile', None), 'address', '')
    address_info = f' Collection address: {owner_address}' if owner_address else ''
    send_mail(
        'Borrow Request Approved',
        f'Your request to borrow "{book.name}" has been approved! '
        f'Please contact the owner to pick up the book.{address_info}',
        'noreply@booksharing.com',
        [borrow_request.requester.email],
        fail_silently=True,
    )
    messages.success(request, 'Request approved successfully.')
    return redirect('admin_requests' if request.user.is_staff and request.META.get('HTTP_REFERER', '').endswith('/admin-panel/requests/') else 'my_requests')


@login_required
def reject_request(request, pk):
    borrow_request = get_object_or_404(BorrowRequest, pk=pk)
    if not (request.user.is_staff or borrow_request.owner == request.user):
        messages.error(request, 'You do not have permission to reject this request.')
        return redirect('my_requests')
    borrow_request.status = 'rejected'
    borrow_request.save()
    # Send rejection email to requester
    send_mail(
        'Borrow Request Rejected',
        f'Your request to borrow "{borrow_request.book.name}" has been rejected.',
        'noreply@booksharing.com',
        [borrow_request.requester.email],
        fail_silently=True,
    )
    messages.success(request, 'Request rejected.')
    return redirect('admin_requests' if request.user.is_staff and request.META.get('HTTP_REFERER', '').endswith('/admin-panel/requests/') else 'my_requests')
