// Initialize tooltips
$(function () {
    $('[data-bs-toggle="tooltip"]').tooltip()
});

// Notification badge animation
function animateNotificationBadge() {
    $('#notification-badge').fadeOut(100).fadeIn(100).fadeOut(100).fadeIn(100);
}

// Mark notification as read when clicked
$(document).on('click', '.notification-item', function() {
    const notificationId = $(this).data('id');
    $.post(`/notifications/${notificationId}/read/`, function(data) {
        if (data.success) {
            loadNotifications();
        }
    });
});

// Auto-hide alerts after 5 seconds
$(document).ready(function(){
    setTimeout(function() {
        $('.alert').fadeOut('slow');
    }, 5000);
});

// Initialize popovers
$(function () {
    $('[data-bs-toggle="popover"]').popover()
});