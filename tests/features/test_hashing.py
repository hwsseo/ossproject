"""기능 1 — 결정적 해시 버킷팅.

같은 (salt, user) 는 언제 어디서 계산해도 같은 버킷(0~9999)이 나와야 한다.
웹(JS)도 같은 알고리즘(FNV-1a 32bit)을 쓰므로 공용 테스트 벡터로 양쪽을 검증한다.
"""
import json
from collections import Counter
from pathlib import Path

import pytest

from server.features.hashing import BUCKETS, bucket, fnv1a_32

VECTOR_FILE = Path(__file__).resolve().parents[2] / "config" / "hash-vectors.json"
VECTORS = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))


def test_fnv1a_known_values():
    # FNV-1a 32bit 표준 값
    assert fnv1a_32("") == 0x811C9DC5
    assert fnv1a_32("a") == 0xE40C292C
    assert fnv1a_32("foobar") == 0xBF9CF968


def test_fnv1a_handles_korean_as_utf8():
    assert fnv1a_32("마으미") == fnv1a_32("마으미")
    assert fnv1a_32("마으미") != fnv1a_32("마으미 ")


def test_bucket_is_deterministic_and_in_range():
    first = bucket("crisis_ui_v2", "user-123")
    for _ in range(100):
        assert bucket("crisis_ui_v2", "user-123") == first
    assert 0 <= first < BUCKETS


def test_bucket_depends_on_salt():
    # 플래그마다 salt 가 달라서, 한 플래그의 1% 사용자가 다른 플래그에서도 늘 1% 에 몰리지 않는다
    users = [f"u{i}" for i in range(2000)]
    a = {u for u in users if bucket("flag_a", u) < 1000}
    b = {u for u in users if bucket("flag_b", u) < 1000}
    overlap = len(a & b) / max(len(a), 1)
    assert overlap < 0.25


def test_bucket_is_roughly_uniform():
    counts = Counter(bucket("uniform", f"user-{i}") // 1000 for i in range(20000))
    assert len(counts) == 10
    for n in counts.values():
        assert 1700 < n < 2300


@pytest.mark.parametrize("vec", VECTORS["vectors"])
def test_shared_vectors_match(vec):
    assert bucket(vec["salt"], vec["user"]) == vec["bucket"]
