"""
Generate architecture diagram as PNG using matplotlib.
Run once to produce week1/diagrams/architecture.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(1, 1, figsize=(16, 11))
ax.set_xlim(0, 16)
ax.set_ylim(0, 11)
ax.set_aspect('equal')
ax.axis('off')
fig.patch.set_facecolor('#FAFBFC')

# Title
ax.text(8, 10.5, 'Mini Ride-Hailing System - Architecture Diagram',
        fontsize=18, fontweight='bold', ha='center', va='center', color='#1a1a2e')
ax.text(8, 10.1, 'Week 1 Deliverable | Microservices Architecture',
        fontsize=11, ha='center', va='center', color='#888')

# -- Helper to draw a box --
def draw_box(ax, x, y, w, h, label, sublabel, color, text_color='white'):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                          facecolor=color, edgecolor='#333', linewidth=1.5, zorder=3)
    ax.add_patch(box)
    ax.text(x + w/2, y + h*0.65, label, fontsize=11, fontweight='bold',
            ha='center', va='center', color=text_color, zorder=4)
    ax.text(x + w/2, y + h*0.28, sublabel, fontsize=8,
            ha='center', va='center', color='#ddd', zorder=4)

# -- Helper to draw an arrow with label --
def draw_arrow(ax, x1, y1, x2, y2, label, label_offset=(0, 0.15), fontsize=7.5):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color='#666', lw=1.3),
                zorder=2)
    mx, my = (x1+x2)/2 + label_offset[0], (y1+y2)/2 + label_offset[1]
    ax.text(mx, my, label, fontsize=fontsize, ha='center', va='center',
            color='#555', zorder=5,
            bbox=dict(boxstyle='round,pad=0.15', facecolor='#FAFBFC', edgecolor='none', alpha=0.85))

# -- Layer labels --
for y, text in [(9.2, 'CLIENTS'), (7.4, 'GATEWAY'), (5.4, 'SERVICES'), (3.2, 'DATA LAYER')]:
    ax.text(0.5, y, text, fontsize=8, color='#aaa', fontstyle='italic', fontweight='bold')

# === LAYER 1: Clients ===
draw_box(ax, 1.5, 8.6, 2.5, 0.9, 'RIDER APP', 'Mobile / Web client', '#4A90D9')
draw_box(ax, 12,  8.6, 2.5, 0.9, 'DRIVER APP', 'Mobile client', '#4A90D9')

# === LAYER 2: API Gateway ===
draw_box(ax, 5.5, 6.8, 5, 1.0, 'API GATEWAY', 'Auth | Rate Limiting | Request Routing', '#E67E22')

# === LAYER 3: Services ===
draw_box(ax, 0.5, 4.7, 3, 1.0, 'DISPATCH SERVICE', 'Rider <-> Driver matching', '#8E44AD')
draw_box(ax, 4.2, 4.7, 3, 1.0, 'PRICING SERVICE', 'Base fare + surge calc', '#27AE60')
draw_box(ax, 7.9, 4.7, 2.8, 1.0, 'TRIP SERVICE', 'Lifecycle management', '#27AE60')
draw_box(ax, 11.4, 4.7, 3.5, 1.0, 'MAP / ROUTING', 'A* routing | Geospatial queries', '#27AE60')

# === LAYER 4: Data Stores ===
draw_box(ax, 3, 2.5, 4, 1.0, 'POSTGRESQL', 'Users | Trips | Payments | Pricing', '#2C3E50')
draw_box(ax, 9, 2.5, 4.5, 1.0, 'REDIS', 'Cache | Pub/Sub | Geospatial index', '#C0392B')

# === ARROWS ===

# Rider App -> API Gateway
draw_arrow(ax, 2.75, 8.6, 6.5, 7.8, 'ride request (HTTPS)', (0, 0.2))

# Driver App -> API Gateway
draw_arrow(ax, 13.25, 8.6, 9.5, 7.8, 'driver lat/lng update', (0, 0.2))

# API Gateway -> Dispatch
draw_arrow(ax, 6.5, 6.8, 2.5, 5.7, 'JWT auth request', (-0.3, 0.2))

# API Gateway -> Pricing
draw_arrow(ax, 7.2, 6.8, 5.7, 5.7, 'fare estimate req', (0, 0.15))

# API Gateway -> Trip
draw_arrow(ax, 8.5, 6.8, 9.0, 5.7, 'trip CRUD ops', (0, 0.15))

# API Gateway -> Map/Routing
draw_arrow(ax, 9.8, 6.8, 12.5, 5.7, 'route/ETA request', (0.3, 0.2))

# Dispatch -> Map/Routing (nearest driver query)
draw_arrow(ax, 3.5, 5.2, 11.4, 5.2, 'nearest driver query', (0, 0.18))

# Dispatch -> Pricing
draw_arrow(ax, 3.5, 4.9, 4.2, 4.9, 'fare check', (0, 0.15))

# Trip -> PostgreSQL
draw_arrow(ax, 9.0, 4.7, 5.5, 3.5, 'persist trip data', (-0.2, 0.15))

# Pricing -> PostgreSQL
draw_arrow(ax, 5.5, 4.7, 5.0, 3.5, 'read pricing rules', (-0.5, 0.15))

# Map/Routing -> Redis
draw_arrow(ax, 12.5, 4.7, 11.5, 3.5, 'GEOSEARCH drivers', (0.3, 0.15))

# Dispatch -> Redis (Pub/Sub)
draw_arrow(ax, 2.0, 4.7, 10.0, 3.5, 'publish match (Pub/Sub)', (0, 0.2))

# Redis -> Driver App (push notification)
draw_arrow(ax, 12.5, 3.5, 13.25, 8.6, 'push ride offer', (0.4, 0))

# -- Legend --
ax.add_patch(FancyBboxPatch((0.5, 0.1), 15, 1.8, boxstyle="round,pad=0.1",
             facecolor='#f5f5f5', edgecolor='#ddd', linewidth=1))
ax.text(1, 1.6, 'Legend', fontsize=10, fontweight='bold', color='#333')

legend_items = [
    ('#4A90D9', 'Client Apps (Rider / Driver)'),
    ('#E67E22', 'API Gateway - single entry point, JWT auth'),
    ('#27AE60', 'Backend Services (Trip, Pricing, Map/Routing)'),
    ('#8E44AD', 'Dispatch Service - matching engine'),
    ('#2C3E50', 'PostgreSQL - relational datastore'),
    ('#C0392B', 'Redis - caching, Pub/Sub, geospatial'),
]

for i, (color, text) in enumerate(legend_items):
    col = i // 3
    row = i % 3
    bx = 1 + col * 7
    by = 1.25 - row * 0.35
    ax.add_patch(plt.Rectangle((bx, by), 0.3, 0.2, facecolor=color, edgecolor='#333', lw=0.8))
    ax.text(bx + 0.5, by + 0.1, text, fontsize=8, va='center', color='#444')

plt.tight_layout(pad=0.5)
plt.savefig('d:/SOCC/week1/diagrams/architecture.png', dpi=150, bbox_inches='tight',
            facecolor='#FAFBFC', edgecolor='none')
print("Saved: week1/diagrams/architecture.png")
