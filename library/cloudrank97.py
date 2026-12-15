"""Durable two-row chart store with a short, disposable process cache."""
import json
from django.core.cache import cache
from .models import CloudRankSnapshot

KINDS = ('movie','tv')

def validate(kind, data):
    if kind not in KINDS or not isinstance(data,dict) or data.get('kind') != kind or not isinstance(data.get('assembled'),str) or not isinstance(data.get('rows'),list) or len(data['rows']) > 10000:
        raise ValueError('Invalid ranking snapshot.')
    if len(json.dumps(data,ensure_ascii=False).encode('utf-8')) > 16_000_000:
        raise ValueError('Ranking snapshot exceeds size limit.')
    return data


def key(kind):
    if kind not in KINDS: raise ValueError('Invalid chart kind.')
    return 'cloud-rank97:'+kind


def save(data):
    kind = data.get('kind')
    validate(kind,data)
    CloudRankSnapshot.objects.update_or_create(kind=kind,defaults={'payload':data})
    cache.delete(key(kind))


def load(kind):
    k = key(kind)
    stored = cache.get(k)
    if stored is not None:
        return stored['data']
    data = CloudRankSnapshot.objects.filter(kind=kind).values_list('payload',flat=True).first()
    cache.set(k,{'data':data},60)
    return data
