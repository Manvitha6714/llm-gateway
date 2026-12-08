import hashlib
import json


def generate_cache_key(prompt, temperature):
    cache_data = {
        "prompt": prompt.strip(),
        "temperature": temperature
    }

    serialized = json.dumps(
        cache_data,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()