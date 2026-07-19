from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from gardens.models import User


def _role_required(role):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.role != role:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


barangay_required = _role_required(User.ROLE_BARANGAY)
lgu_required = _role_required(User.ROLE_LGU)
staff_required = _role_required(User.ROLE_STAFF)
