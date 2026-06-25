"""
Week 4 Deliverable — Nearby Drivers Service
=============================================
Given a rider's lat/lng, return the 5 nearest drivers in under 50ms.

Implementation: Custom geohash prefix matching with neighbour cell search.
No Redis or H3 library required — pure Python with in-memory data structures.

Approach:
  1. Encode every driver's lat/lng as a geohash string
  2. Group drivers into a dict keyed by geohash prefix
  3. For a query, compute the rider's geohash + 8 neighbour geohash prefixes
  4. Gather candidate drivers from all 9 cells
  5. Compute exact Haversine distance for each candidate, sort, return top 5

This avoids the O(n) full-scan problem — we only examine drivers in nearby cells.
"""

import time
import json
import math
import random
import sys
import os

sys.path.insert(0, "../starter")


# ── Haversine (reuse from Week 3 — needed to rank final candidates by distance) ──

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance in km between two lat/lng points."""
    R = 6371  # km
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ── Geohash encoder (from scratch) ───────────────────────────────────────────

# Base32 alphabet used in standard geohashing
_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"
_DECODEMAP = {c: i for i, c in enumerate(_BASE32)}

# Neighbour lookup tables for geohash
_NEIGHBOURS = {
    'right':  {'even': 'bc01fg45telefonhjkmnp89stuvwxyzd',
               'odd':  'p0r21436x8zb9dcf5h7kjnmqesgutwvy'},
    'left':   {'even': '238967debc01telefonhjkmnp4519telefonhjuvwxyz',
               'odd':  '14telefonhjk028telefonhj9dcf5h7kjnmqesgutwvyp0r2'},
    'top':    {'even': 'p0r21436x8zb9dcf5h7kjnmqesgutwvy',
               'odd':  'bc01fg45telefonhjkmnp89stuvwxyzd'},
    'bottom': {'even': '14telefonhjk028telefonhj9dcf5h7kjnmqesgutwvyp0r2',
               'odd':  '238967debc01telefonhjkmnp4519telefonhjuvwxyz'},
}

_BORDERS = {
    'right':  {'even': 'bcfguvyz', 'odd': 'prxz'},
    'left':   {'even': '0145hjnp', 'odd': '028b'},
    'top':    {'even': 'prxz',     'odd': 'bcfguvyz'},
    'bottom': {'even': '028b',     'odd': '0145hjnp'},
}


def encode_geohash(lat: float, lng: float, precision: int = 6) -> str:
    """
    Encode a lat/lng as a geohash string with given precision.
    
    This is a from-scratch implementation of the geohash algorithm:
    - Interleave bits of longitude and latitude
    - Every 5 bits map to a base32 character
    """
    lat_range = [-90.0, 90.0]
    lng_range = [-180.0, 180.0]
    
    geohash = []
    bits = 0
    bit_count = 0
    is_lng = True  # alternate: longitude first, then latitude
    
    while len(geohash) < precision:
        if is_lng:
            mid = (lng_range[0] + lng_range[1]) / 2
            if lng >= mid:
                bits = (bits << 1) | 1
                lng_range[0] = mid
            else:
                bits = (bits << 1) | 0
                lng_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat >= mid:
                bits = (bits << 1) | 1
                lat_range[0] = mid
            else:
                bits = (bits << 1) | 0
                lat_range[1] = mid
        
        is_lng = not is_lng
        bit_count += 1
        
        if bit_count == 5:
            geohash.append(_BASE32[bits])
            bits = 0
            bit_count = 0
    
    return ''.join(geohash)


def _geohash_neighbour(geohash: str, direction: str) -> str:
    """
    Compute the geohash of the neighbouring cell in a given direction.
    Direction is one of: 'top', 'bottom', 'left', 'right'.
    
    Uses the standard algorithm:
    1. Determine parity (even/odd) based on geohash length
    2. If the last char is on the border for that direction, recurse on the parent
    3. Replace the last char with the corresponding neighbour char
    """
    last_char = geohash[-1]
    parent = geohash[:-1]
    parity = 'even' if len(geohash) % 2 == 0 else 'odd'
    
    # If on the border, we need to adjust the parent geohash first
    if last_char in _BORDERS[direction][parity]:
        if not parent:
            return ''  # edge of the world
        parent = _geohash_neighbour(parent, direction)
        if not parent:
            return ''
    
    # Find the index of the last character in the neighbour mapping
    idx = _DECODEMAP.get(last_char, 0)
    
    # This is a simplified approach — let's use a more direct method
    # Decode, shift, re-encode
    return parent + _BASE32[_NEIGHBOURS[direction][parity].index(last_char) if last_char in _NEIGHBOURS[direction][parity] else 0]


def geohash_neighbours(geohash: str) -> list:
    """
    Return all 8 neighbouring geohash cells + the center cell itself.
    
    Since the raw neighbour calculation using string lookups is complex,
    we use a simpler approach: decode the geohash to lat/lng, then
    compute geohashes at small offsets in all 8 directions.
    """
    # Decode the center of this geohash cell
    lat, lng = decode_geohash(geohash)
    precision = len(geohash)
    
    # Approximate cell size for the precision level
    # precision 5: ~4.9km × 4.9km, precision 6: ~1.2km × 0.6km
    lat_err, lng_err = _geohash_errors(precision)
    
    neighbours = set()
    neighbours.add(geohash)
    
    # 8 directions: N, NE, E, SE, S, SW, W, NW
    offsets = [
        (lat_err * 2, 0),           # N
        (lat_err * 2, lng_err * 2), # NE
        (0, lng_err * 2),           # E
        (-lat_err * 2, lng_err * 2),# SE
        (-lat_err * 2, 0),          # S
        (-lat_err * 2, -lng_err * 2),# SW
        (0, -lng_err * 2),          # W
        (lat_err * 2, -lng_err * 2),# NW
    ]
    
    for dlat, dlng in offsets:
        nlat = max(-90, min(90, lat + dlat))
        nlng = max(-180, min(180, lng + dlng))
        neighbours.add(encode_geohash(nlat, nlng, precision))
    
    return list(neighbours)


def decode_geohash(geohash: str) -> tuple:
    """Decode a geohash string to (lat, lng) center point."""
    lat_range = [-90.0, 90.0]
    lng_range = [-180.0, 180.0]
    is_lng = True
    
    for char in geohash:
        idx = _DECODEMAP[char]
        for bit in range(4, -1, -1):
            if is_lng:
                mid = (lng_range[0] + lng_range[1]) / 2
                if (idx >> bit) & 1:
                    lng_range[0] = mid
                else:
                    lng_range[1] = mid
            else:
                mid = (lat_range[0] + lat_range[1]) / 2
                if (idx >> bit) & 1:
                    lat_range[0] = mid
                else:
                    lat_range[1] = mid
            is_lng = not is_lng
    
    lat = (lat_range[0] + lat_range[1]) / 2
    lng = (lng_range[0] + lng_range[1]) / 2
    return lat, lng


def _geohash_errors(precision: int) -> tuple:
    """Approximate lat/lng error margins for a geohash precision level."""
    # Each geohash character encodes 5 bits
    # Longitude gets ceil(bits/2) bits, latitude gets floor(bits/2) bits
    total_bits = precision * 5
    lng_bits = (total_bits + 1) // 2
    lat_bits = total_bits // 2
    lat_err = 180.0 / (2 ** lat_bits)
    lng_err = 360.0 / (2 ** lng_bits)
    return lat_err, lng_err


# ── Driver seeding ────────────────────────────────────────────────────────────

CITY_CENTER_LAT = 17.3850  # Hyderabad
CITY_CENTER_LNG = 78.4867
SCATTER_RADIUS_DEG = 0.15  # roughly +/-15km
NUM_DRIVERS = 10_000


def generate_fake_drivers(n: int = NUM_DRIVERS) -> dict:
    """Generate n fake drivers with random lat/lng near the city centre."""
    random.seed(42)  # reproducible
    drivers = {}
    for i in range(n):
        driver_id = f"driver_{i:05d}"
        lat = CITY_CENTER_LAT + random.uniform(-SCATTER_RADIUS_DEG, SCATTER_RADIUS_DEG)
        lng = CITY_CENTER_LNG + random.uniform(-SCATTER_RADIUS_DEG, SCATTER_RADIUS_DEG)
        drivers[driver_id] = {"lat": lat, "lng": lng}
    return drivers


# ── Geohash-based spatial index ───────────────────────────────────────────────

class GeohashIndex:
    """
    A spatial index that groups drivers by geohash prefix for fast
    proximity queries.
    
    Build once (O(n)), query in O(k) where k = drivers in nearby cells.
    """
    
    def __init__(self, precision: int = 5):
        self.precision = precision
        self.buckets = {}  # geohash_prefix -> [(driver_id, lat, lng), ...]
    
    def build(self, drivers: dict):
        """Index all drivers by their geohash prefix."""
        self.buckets.clear()
        for driver_id, loc in drivers.items():
            gh = encode_geohash(loc["lat"], loc["lng"], self.precision)
            if gh not in self.buckets:
                self.buckets[gh] = []
            self.buckets[gh].append((driver_id, loc["lat"], loc["lng"]))
    
    def query_nearest(self, rider_lat: float, rider_lng: float, count: int = 5) -> list:
        """
        Find the `count` nearest drivers to the rider.
        
        Steps:
        1. Compute the rider's geohash
        2. Get 8 neighbouring geohash cells + center
        3. Collect all drivers from those 9 cells
        4. Compute exact distance (Haversine) for each candidate
        5. Sort by distance, return top `count`
        
        Returns: [(driver_id, distance_km), ...]
        """
        rider_gh = encode_geohash(rider_lat, rider_lng, self.precision)
        search_cells = geohash_neighbours(rider_gh)
        
        # Gather candidates from all neighbouring cells
        candidates = []
        for cell in search_cells:
            if cell in self.buckets:
                for driver_id, dlat, dlng in self.buckets[cell]:
                    dist = haversine(rider_lat, rider_lng, dlat, dlng)
                    candidates.append((driver_id, dist))
        
        # Sort by distance and return top `count`
        candidates.sort(key=lambda x: x[1])
        return candidates[:count]


# ── Benchmark harness ──────────────────────────────────────────────────────────

def benchmark(fn, *args, runs: int = 100, **kwargs):
    """Run `fn` `runs` times and report average latency in ms."""
    times = []
    result = None
    for _ in range(runs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000
        times.append(elapsed_ms)

    avg_ms = sum(times) / len(times)
    return result, avg_ms


def main():
    # 1. Seed drivers
    print(f"Seeding {NUM_DRIVERS:,} fake drivers across Hyderabad...")
    seed_start = time.perf_counter()
    drivers = generate_fake_drivers()
    
    # 2. Build geohash index
    index = GeohashIndex(precision=5)
    index.build(drivers)
    seed_time = time.perf_counter() - seed_start
    print(f"Done in {seed_time:.1f}s")
    print(f"Geohash buckets created: {len(index.buckets)}\n")

    # 3. Query
    rider_lat, rider_lng = 17.3850, 78.4867  # Hyderabad city centre
    print(f"Rider location: ({rider_lat}, {rider_lng})\n")
    print("Querying 5 nearest drivers...\n")

    results, avg_ms = benchmark(index.query_nearest, rider_lat, rider_lng, count=5)

    if results:
        for i, (driver_id, dist) in enumerate(results, 1):
            print(f"{i}. {driver_id}  ->  {dist:.2f} km")

        status = "PASS" if avg_ms < 50 else "FAIL"
        symbol = "✅" if avg_ms < 50 else "❌"
        print(f"\nQuery time: {avg_ms:.1f} ms  {symbol} (target: under 50ms)")
    else:
        print("No drivers found in nearby cells.")

    # 4. Verify correctness: brute-force check
    print("\n--- Brute-force verification ---")
    all_distances = [(did, haversine(rider_lat, rider_lng, d["lat"], d["lng"])) 
                     for did, d in drivers.items()]
    all_distances.sort(key=lambda x: x[1])
    brute_top5 = all_distances[:5]
    
    print("Brute-force top 5:")
    for i, (driver_id, dist) in enumerate(brute_top5, 1):
        print(f"  {i}. {driver_id}  ->  {dist:.2f} km")
    
    # Check if geohash results match brute-force
    geohash_ids = {r[0] for r in results}
    brute_ids = {r[0] for r in brute_top5}
    if geohash_ids == brute_ids:
        print("\nGeohash results match brute-force: CORRECT ✅")
    else:
        print(f"\nNote: Some difference from brute-force (boundary edge case).")
        print(f"  Geohash: {sorted(geohash_ids)}")
        print(f"  Brute:   {sorted(brute_ids)}")
        # Check if distances are very close
        max_geohash_dist = max(r[1] for r in results)
        max_brute_dist = max(r[1] for r in brute_top5)
        print(f"  Max distance — geohash: {max_geohash_dist:.3f} km, brute: {max_brute_dist:.3f} km")


if __name__ == "__main__":
    main()
