from app.data.classifier import classify_notes


def test_classify_pre_obso() -> None:
    res = classify_notes("PRE OBSO - Gestita da programma obsolescenza")
    assert res.scope_category == "PRE_OBSO"


def test_classify_secret_case_insensitive() -> None:
    res = classify_notes("  secret - ExaCC non supporta secret")
    assert res.scope_category == "SECRET"


def test_classify_unused() -> None:
    res = classify_notes("Unused - non piu utile, da dismettere")
    assert res.scope_category == "UNUSED"


def test_classify_primary() -> None:
    res = classify_notes("Primaria - cutover confermato")
    assert res.scope_category == "IN_SCOPE"
    assert res.instance_role == "PRIMARY"
    assert res.linked_primary_sid is None


def test_classify_secondary_with_primary_reference() -> None:
    res = classify_notes("Secondaria (primaria: orclcbpr1) - attendere migrazione primaria")
    assert res.scope_category == "IN_SCOPE"
    assert res.instance_role == "SECONDARY"
    assert res.linked_primary_sid == "ORCLCBPR1"
