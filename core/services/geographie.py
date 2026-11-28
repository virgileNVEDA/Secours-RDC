import math
from core.models import StructureSante

def _distance_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _proches_structures(lat, lng, limit=3):
    structs = []
    for s in StructureSante.objects.exclude(latitude=None).exclude(longitude=None):
        d = _distance_km(lat, lng, s.latitude, s.longitude)
        structs.append((d, s))
    structs.sort(key=lambda x: x[0])
    return structs[:limit]


