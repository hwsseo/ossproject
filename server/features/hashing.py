"""결정적 해시 버킷팅.

사용자를 0~9999 버킷 중 하나에 고정 배치한다. 버킷이 10000개라 0.01% 단위까지 비율을 나눌 수 있다
(예: Canary 1% = 버킷 0~99).

- 알고리즘: FNV-1a 32bit — 빠르고, 의존성이 없고, JS 에서도 똑같이 구현할 수 있다.
- 입력: ``"{salt}:{user}"`` — salt(플래그·실험 이름)가 달라지면 배치도 달라져서
  한 플래그의 일부 사용자가 모든 플래그에서 늘 같은 쪽에 몰리지 않는다.
- 웹(`web/js/flags.js`)과 같은 결과가 나오는지는 `config/hash-vectors.json` 으로 양쪽에서 검증한다.
"""

BUCKETS = 10_000

_FNV_OFFSET = 0x811C9DC5
_FNV_PRIME = 0x01000193
_MASK32 = 0xFFFFFFFF


def fnv1a_32(text: str) -> int:
    """문자열(UTF-8 바이트)의 FNV-1a 32bit 해시."""
    h = _FNV_OFFSET
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * _FNV_PRIME) & _MASK32
    return h


def bucket(salt: str, user: str) -> int:
    """(salt, user) 를 0 이상 BUCKETS 미만의 정수로 고정 배치한다."""
    return fnv1a_32(f"{salt}:{user}") % BUCKETS
