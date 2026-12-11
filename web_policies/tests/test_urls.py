from django.urls import reverse


def test_policy_urls():
    assert reverse('web_policies:policies_list') == '/policies/'
    assert reverse('web_policies:statistics') == '/policies/statistics/'
    assert reverse('web_policies:policy_create') == '/policies/new/'
    assert reverse('web_policies:by_user', args=(1,)) == '/policies/by-user/1/'
    assert reverse('web_policies:policy_detail', args=(1,)) == '/policies/1/'
    assert reverse('web_policies:policy_edit', args=(1,)) == '/policies/1/edit/'
    assert reverse('web_policies:policy_cancel', args=(1,)) == '/policies/1/cancel/'
