BUCKETS = 10000


def fnv1a_32(text):
    h = 0x811C9DC5
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def bucket(salt, user):
    return fnv1a_32(salt + ":" + user) % BUCKETS
