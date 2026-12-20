import pytest

from knowledge_factory.wiki.search import TfidfIndex, build_search_index


def test_build_search_index_default_is_tfidf():
    assert isinstance(build_search_index(), TfidfIndex)
    assert isinstance(build_search_index("tfidf"), TfidfIndex)


def test_build_search_index_rejects_unknown_backend():
    with pytest.raises(ValueError):
        build_search_index("not-a-backend")


def test_tfidf_index_empty_query_returns_nothing():
    index = TfidfIndex()
    index.build({})
    assert index.query("anything") == []
