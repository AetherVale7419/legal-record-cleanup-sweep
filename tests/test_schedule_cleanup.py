from schedule_cleanup import default_idempotency_key


def test_default_idempotency_key_is_stable_for_one_deployment() -> None:
    task_url = "https://legal.example.com/cleanup/sweep"

    assert default_idempotency_key(task_url) == default_idempotency_key(task_url)


def test_default_idempotency_key_changes_with_deployment_url() -> None:
    first = default_idempotency_key("https://one.example.com/cleanup/sweep")
    second = default_idempotency_key("https://two.example.com/cleanup/sweep")

    assert first != second
