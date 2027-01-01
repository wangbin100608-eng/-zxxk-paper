# -*- coding: utf-8 -*-
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, Polygon

plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

def save(fig, name):
    fig.savefig(f'figs/{name}', dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)

# ---- Q8: 圆 C、弦 AB、中点 M、P 的轨迹圆 ----
fig, ax = plt.subplots(figsize=(4.2, 4.2))
C = (-3, -3); rC = 2
O2 = (3, 3); r2 = 2 * np.sqrt(2)
ax.add_patch(Circle(C, rC, fill=False, lw=1.2))
ax.add_patch(Circle(O2, r2, fill=False, lw=1.0, ls='--'))
A = (-1, -3); B = (-3, -1); M = (-2, -2); P = (1, 1)
ax.plot([A[0], B[0]], [A[1], B[1]], 'k-', lw=1.2)
ax.plot([P[0], C[0]], [P[1], C[1]], 'k-', lw=1.0)
ax.plot([-3, 3], [-3, 3], 'k:', lw=0.8)
for pt, lab, dx, dy in [(C, 'C', 0.1, -0.35), (A, 'A', 0.1, 0.05), (B, 'B', -0.35, 0.1),
                        (M, 'M', 0.15, -0.4), (P, 'P', 0.12, 0.12), (O2, 'O′', 0.1, 0.1)]:
    ax.plot(*pt, 'ko', ms=3)
    ax.text(pt[0] + dx, pt[1] + dy, lab, fontsize=10)
ax.set_xlim(-6.5, 6.5); ax.set_ylim(-6.5, 6.5)
ax.set_aspect('equal'); ax.grid(False)
ax.set_xlabel('x'); ax.set_ylabel('y')
save(fig, 'fig8.png')

# ---- Q9: 韦恩图（阴影 A∪B̄ = B̄） ----
fig, ax = plt.subplots(figsize=(4.4, 2.8))
ax.add_patch(Rectangle((0, 0), 10, 6, facecolor='#cfe3f7', edgecolor='k', lw=1.2))
ax.add_patch(Circle((6.8, 3), 1.7, facecolor='white', edgecolor='k', lw=1.0))
ax.add_patch(Circle((3.2, 3), 1.7, fill=False, edgecolor='k', lw=1.0))
ax.text(0.2, 5.4, 'Ω', fontsize=11)
ax.text(2.9, 2.9, 'A', fontsize=11)
ax.text(6.5, 2.9, 'B', fontsize=11)
ax.text(5.0, 0.4, '阴影：A ∪ B̄（= B̄）', ha='center', fontsize=8.5)
ax.set_xlim(-0.4, 10.4); ax.set_ylim(-0.3, 6.4)
ax.axis('off')
save(fig, 'fig9.png')

# ---- Q16: 椭圆、F、B、M、切线 l、N、△BFN ----
fig, ax = plt.subplots(figsize=(4.6, 4.0))
t = np.linspace(0, 2 * np.pi, 400)
a, b = np.sqrt(6), np.sqrt(3)
ax.plot(a * np.cos(t), b * np.sin(t), 'k-', lw=1.2)
F = (-np.sqrt(3), 0); Bp = (0, np.sqrt(3)); M = (-np.sqrt(3) / 2, np.sqrt(3) / 2)
N = (-2, 1)
ax.add_patch(Polygon([F, Bp, N], closed=True, facecolor='#e8e8e8', edgecolor='none', alpha=0.7))
ax.plot([-3.2, 0.2], [-0.2, 3.2], 'k-', lw=1.0)          # l: y = x + 3
ax.plot([F[0], N[0]], [F[1], N[1]], 'k-', lw=1.0)         # FN
ax.plot([Bp[0], N[0]], [Bp[1], N[1]], 'k-', lw=1.0)       # BN
ax.plot([Bp[0], F[0]], [Bp[1], F[1]], 'k-', lw=1.0)       # BF
ax.plot([M[0]], [M[1]], 'ko', ms=3)
for pt, lab, dx, dy in [(F, 'F', -0.35, 0.1), (Bp, 'B', 0.1, 0.05), (M, 'M', -0.1, 0.15), (N, 'N', -0.1, -0.4)]:
    ax.plot(*pt, 'ko', ms=3)
    ax.text(pt[0] + dx, pt[1] + dy, lab, fontsize=10)
ax.text(0.1, 2.9, 'l', fontsize=10)
ax.set_xlim(-3.5, 3.2); ax.set_ylim(-2.3, 3.3)
ax.set_aspect('equal')
ax.set_xlabel('x'); ax.set_ylabel('y')
save(fig, 'fig16.png')
print('done')
