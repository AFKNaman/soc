"""
Week 3 Deliverable — A* on a Real City Road Network
=====================================================
Implement A* using Haversine as the heuristic on an OSMnx road graph.
Then compare it against Dijkstra to measure how many fewer nodes it explores.

Rules:
  - Implement haversine() yourself (no geopy, no haversine library)
  - Implement astar() yourself (no nx.astar_path, no ox.shortest_path)
  - You MAY use: osmnx, heapq, math, matplotlib or folium for visualisation

Your implementation must:
  1. Download the road graph for your chosen city (from starter/points.py)
  2. Snap origin and destination lat/lng to the nearest graph nodes
  3. Run A* and return the path + total distance + nodes explored count
  4. Run your Week 2 Dijkstra on the same query (adapted for OSMnx graph)
  5. Print a comparison table
  6. Visualise the A* route on a map and save it
"""

import heapq
import math
import os
import sys
from pathlib import Path

import osmnx as ox

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "starter"))
from points import ORIGIN_LAT, ORIGIN_LNG, DEST_LAT, DEST_LNG, LABEL

os.makedirs("output", exist_ok=True)
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def console_safe(text: str) -> str:
    return text.encode("ascii", errors="replace").decode("ascii")


# ── Haversine heuristic ───────────────────────────────────────────────────────

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Return the great-circle distance in metres between two lat/lng points.
    Implemented from scratch using the Haversine formula.

    Formula:
        a = sin²(Δφ/2) + cos(φ1) · cos(φ2) · sin²(Δλ/2)
        c = 2 · atan2(√a, √(1−a))
        d = R · c

    where φ = latitude, λ = longitude (in radians), R = Earth's radius (6,371,000 m)
    """
    R = 6_371_000  # Earth's radius in metres

    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    # Haversine formula
    a = (math.sin(delta_phi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


# ── A* implementation ─────────────────────────────────────────────────────────

def astar(G, origin_node: int, dest_node: int) -> tuple[list, float, int]:
    """
    Run A* on the OSMnx graph G from origin_node to dest_node.
    Use haversine() as the heuristic (straight-line distance to destination).

    Args:
        G:            OSMnx MultiDiGraph
        origin_node:  integer node ID (from ox.nearest_nodes)
        dest_node:    integer node ID

    Returns:
        path:          list of node IDs from origin to destination
        distance:      total path length in metres
        nodes_explored: how many nodes were popped from the heap
    """
    dest_lat = G.nodes[dest_node]['y']
    dest_lon = G.nodes[dest_node]['x']

    # g_score[node] = cost of cheapest path from origin to node found so far
    g_score = {origin_node: 0}

    # f_score[node] = g_score[node] + heuristic estimate to destination
    h_start = haversine(G.nodes[origin_node]['y'], G.nodes[origin_node]['x'],
                        dest_lat, dest_lon)
    f_score = {origin_node: h_start}

    # Min-heap: (f_score, tiebreaker_counter, node)
    counter = 0
    heap = [(f_score[origin_node], counter, origin_node)]

    # Track path reconstruction
    previous = {}
    visited = set()
    nodes_explored = 0

    while heap:
        current_f, _, current_node = heapq.heappop(heap)

        # Skip if already visited
        if current_node in visited:
            continue

        visited.add(current_node)
        nodes_explored += 1

        # Reached destination — reconstruct path
        if current_node == dest_node:
            path = []
            node = dest_node
            while node is not None:
                path.append(node)
                node = previous.get(node)
            path.reverse()
            return path, g_score[dest_node], nodes_explored

        # Explore neighbours
        for neighbour in G.successors(current_node):
            if neighbour in visited:
                continue

            # Get edge weight (minimum length across parallel edges)
            edge_data = G[current_node][neighbour]
            edge_length = min(d.get('length', float('inf')) for d in edge_data.values())

            tentative_g = g_score[current_node] + edge_length

            if tentative_g < g_score.get(neighbour, float('inf')):
                previous[neighbour] = current_node
                g_score[neighbour] = tentative_g

                # Heuristic: straight-line distance to destination
                h = haversine(G.nodes[neighbour]['y'], G.nodes[neighbour]['x'],
                              dest_lat, dest_lon)
                f = tentative_g + h
                f_score[neighbour] = f

                counter += 1
                heapq.heappush(heap, (f, counter, neighbour))

    # No path found
    return [], 0.0, nodes_explored


# ── Dijkstra (for comparison) ─────────────────────────────────────────────────

def dijkstra(G, origin_node: int, dest_node: int) -> tuple[list, float, int]:
    """
    Run Dijkstra on the same OSMnx graph.
    Same interface as astar() — returns (path, distance, nodes_explored).

    This is the same algorithm as Week 2 but adapted for:
      - OSMnx MultiDiGraph instead of a plain adjacency list
      - Stopping early when dest_node is reached
    """
    distances = {origin_node: 0}
    previous = {}
    visited = set()
    nodes_explored = 0

    counter = 0
    heap = [(0, counter, origin_node)]

    while heap:
        current_dist, _, current_node = heapq.heappop(heap)

        if current_node in visited:
            continue

        visited.add(current_node)
        nodes_explored += 1

        # Early termination when destination is reached
        if current_node == dest_node:
            path = []
            node = dest_node
            while node is not None:
                path.append(node)
                node = previous.get(node)
            path.reverse()
            return path, distances[dest_node], nodes_explored

        # Explore neighbours
        for neighbour in G.successors(current_node):
            if neighbour in visited:
                continue

            edge_data = G[current_node][neighbour]
            edge_length = min(d.get('length', float('inf')) for d in edge_data.values())

            new_dist = current_dist + edge_length

            if new_dist < distances.get(neighbour, float('inf')):
                distances[neighbour] = new_dist
                previous[neighbour] = current_node
                counter += 1
                heapq.heappush(heap, (new_dist, counter, neighbour))

    return [], 0.0, nodes_explored


# ── Visualisation ─────────────────────────────────────────────────────────────

def visualise_route(G, path: list, filename: str = "output/route_map.html"):
    """
    Plot the route on an interactive map using folium and save as HTML.
    If folium is not installed, fall back to a static matplotlib plot.
    """
    try:
        import folium

        # Centre map on the midpoint of the route
        lats = [G.nodes[n]['y'] for n in path]
        lngs = [G.nodes[n]['x'] for n in path]
        center_lat = sum(lats) / len(lats)
        center_lng = sum(lngs) / len(lngs)

        m = folium.Map(location=[center_lat, center_lng], zoom_start=14)

        # Draw route polyline
        route_coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in path]
        folium.PolyLine(
            route_coords,
            weight=5,
            color='#3388ff',
            opacity=0.8
        ).add_to(m)

        # Add markers for origin and destination
        folium.Marker(
            location=[lats[0], lngs[0]],
            popup="Origin",
            icon=folium.Icon(color='green', icon='play')
        ).add_to(m)
        folium.Marker(
            location=[lats[-1], lngs[-1]],
            popup="Destination",
            icon=folium.Icon(color='red', icon='stop')
        ).add_to(m)

        m.save(filename)
        print(f"Interactive map saved to: {filename}")

    except ImportError:
        # fallback: matplotlib static plot
        fig, ax = ox.plot_graph_route(G, path, route_linewidth=3, node_size=0, show=False)
        png_path = filename.replace(".html", ".png")
        fig.savefig(png_path, dpi=150, bbox_inches="tight")
        print(f"Static map saved to: {png_path}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"Route: {console_safe(LABEL)}")
    print(f"  Origin:      ({ORIGIN_LAT}, {ORIGIN_LNG})")
    print(f"  Destination: ({DEST_LAT}, {DEST_LNG})\n")

    # 1. Download road network near the selected route.
    print("Loading road network (cached after first run)...", flush=True)
    midpoint = ((ORIGIN_LAT + DEST_LAT) / 2, (ORIGIN_LNG + DEST_LNG) / 2)
    G = ox.graph_from_point(midpoint, dist=8_000, network_type="drive")
    print(f"Graph: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges\n")

    # 2. Snap coordinates to nearest graph nodes
    origin_node = ox.nearest_nodes(G, X=ORIGIN_LNG, Y=ORIGIN_LAT)
    dest_node   = ox.nearest_nodes(G, X=DEST_LNG,   Y=DEST_LAT)

    # 3. Run A*
    astar_path, astar_dist, astar_explored = astar(G, origin_node, dest_node)

    # 4. Run Dijkstra
    dijkstra_path, dijkstra_dist, dijkstra_explored = dijkstra(G, origin_node, dest_node)

    # 5. Print comparison
    print(f"Query: ({ORIGIN_LAT}, {ORIGIN_LNG}) -> ({DEST_LAT}, {DEST_LNG})")
    print("-" * 55)
    print(f"{'Algorithm':<12} {'Nodes explored':>16} {'Distance':>12}")
    print("-" * 42)
    print(f"{'A*':<12} {astar_explored:>16,} {astar_dist/1000:>11.2f} km")
    print(f"{'Dijkstra':<12} {dijkstra_explored:>16,} {dijkstra_dist/1000:>11.2f} km")

    if dijkstra_explored > 0:
        saving = (1 - astar_explored / dijkstra_explored) * 100
        print(f"\nA* explored {saving:.0f}% fewer nodes for the same result.")

    # 6. Visualise
    if astar_path:
        visualise_route(G, astar_path, str(OUTPUT_DIR / "route_map.html"))


if __name__ == "__main__":
    main()
