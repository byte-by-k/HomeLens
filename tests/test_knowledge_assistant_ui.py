from ui.knowledge_assistant import _real_property_namespaces


def test_diagnostic_namespaces_are_hidden_from_property_selector() -> None:
    namespaces = {
        "homelens-real-property": 331,
        "homelens-diagnostic-tax-record": 3,
        "homelens-diagnostic-individual-files": 331,
    }
    assert _real_property_namespaces(namespaces) == {
        "homelens-real-property": 331
    }
