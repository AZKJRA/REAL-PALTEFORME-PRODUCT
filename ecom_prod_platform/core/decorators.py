from django.contrib.auth.decorators import user_passes_test

def role_required(*roles):
    def check(user):
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return user.role in roles
    return user_passes_test(check)

def manager_required(view):
    return role_required("MANAGER")(view)

def manager_or_callcenter(view):
    return role_required("MANAGER", "CALLCENTER")(view)

def manager_or_vendor(view):
    return role_required("MANAGER", "VENDOR")(view)
