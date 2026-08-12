from django.shortcuts import redirect


def staff_required(view_func):

    def wrapper(request, *args, **kwargs):

        if (
            not request.user.is_authenticated
            or request.user.account_type != "STAFF"
        ):
            return redirect("dashboard")

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper