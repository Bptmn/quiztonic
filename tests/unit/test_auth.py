from quiztonic.domain.api_keys import generate_api_key, hash_api_key, key_id, verify_api_key


def test_hash_and_verify_roundtrip() -> None:
    key = generate_api_key()
    h = hash_api_key(key)
    assert key.startswith("qt_")
    assert len(h) == 64
    assert verify_api_key(key, ["0" * 64, h]) == key_id(h) == h[:8]
    assert verify_api_key("wrong", [h]) is None
    assert verify_api_key(key, []) is None
