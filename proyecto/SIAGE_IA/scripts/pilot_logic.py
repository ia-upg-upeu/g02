def batch_size_at(index, total, accumulation=8):
    if not 0 <= index < total or accumulation < 1: raise ValueError('invalid batch')
    return min(accumulation,total-(index//accumulation)*accumulation)

def validate_prefix(prefix_ids, full_ids, limit=256):
    if not prefix_ids or len(full_ids)>limit or len(prefix_ids)>=len(full_ids) or list(full_ids[:len(prefix_ids)])!=list(prefix_ids): raise ValueError('Invalid chat-template prefix or sequence')
    return len(prefix_ids)
