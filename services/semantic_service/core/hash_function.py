import hashlib

def sha256_hash(data: str|bytes|bytearray) -> str:
    h = hashlib.sha256()
    if isinstance(data, str):
        h.update(data.encode('utf-8'))
    elif isinstance(data, (bytes, bytearray)):
        h.update(data)
    else:
        raise TypeError(f"invalid type: {type(data)}")
    return h.hexdigest()