import pytest

from chat.models import Conversation


@pytest.fixture
def inbox(make_user, make_document):
    asha = make_user("asha")
    docs = [make_document(asha, f"doc-{i}") for i in range(3)]
    for n in range(10):
        conv = Conversation.objects.create(owner=asha, title=f"Q{n}")
        conv.documents.set(docs)


def render(queryset) -> list[str]:
    return [
        f"{c.owner.username}: {[d.title for d in c.documents.all()]}" for c in queryset
    ]


def test_naive_inbox_is_n_plus_one(inbox, django_assert_num_queries):
    with django_assert_num_queries(21):
        render(Conversation.objects.all())


def test_optimized_inbox_uses_two_queries(inbox, django_assert_num_queries):
    qs = Conversation.objects.select_related("owner").prefetch_related("documents")
    with django_assert_num_queries(2):
        render(qs)
