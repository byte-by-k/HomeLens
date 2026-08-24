from langchain_core.documents import Document
from pinecone.exceptions import NotFoundException

from rag.config import RAGSettings
from rag.vector_store import PineconeStore, build_namespace


class FakeVectorStore:
    def __init__(self, **kwargs) -> None:
        self.added = []

    def add_documents(self, documents, ids):
        self.added.extend(zip(ids, documents))


class FakeClient:
    def describe_index(self, name):
        return {"dimension": 1536}


def test_pinecone_adapter_uses_chunk_ids() -> None:
    stores = []

    def factory(**kwargs):
        store = FakeVectorStore(**kwargs)
        stores.append(store)
        return store

    adapter = PineconeStore(
        RAGSettings(pinecone_api_key="test"), object(), FakeClient(), factory
    )
    document = Document(page_content="text", metadata={"chunk_id": "stable-id"})
    assert adapter.add_documents([document], "namespace") == 1
    assert stores[0].added[0][0] == "stable-id"


def test_namespace_is_sanitized() -> None:
    assert build_namespace("homelens", "123 Main St, NJ") == "homelens-123-main-st-nj"


class MissingNamespaceIndex:
    def delete(self, **kwargs):
        raise NotFoundException(status=404, reason="Namespace not found")


class MissingNamespaceClient(FakeClient):
    def Index(self, name):
        return MissingNamespaceIndex()


def test_deleting_a_new_namespace_is_a_safe_no_op() -> None:
    adapter = PineconeStore(
        RAGSettings(pinecone_api_key="test"),
        object(),
        MissingNamespaceClient(),
    )
    adapter.delete_namespace("new-property")


class NamespaceStats:
    namespaces = {
        "property-one": {"vector_count": 12},
        "property-two": {"vector_count": 5},
    }


class NamespaceIndex:
    def describe_index_stats(self):
        return NamespaceStats()


class NamespaceClient(FakeClient):
    def Index(self, name):
        return NamespaceIndex()


def test_existing_namespaces_can_be_listed_for_reconnection() -> None:
    adapter = PineconeStore(
        RAGSettings(pinecone_api_key="test"), object(), NamespaceClient()
    )
    assert adapter.list_namespaces() == {"property-one": 12, "property-two": 5}
