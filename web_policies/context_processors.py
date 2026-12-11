def navigation_context(request):
    return {
        'is_policy_manager': (
            request.user.is_authenticated
            and request.user.has_perm('web_policies.change_policy')
        ),
    }
