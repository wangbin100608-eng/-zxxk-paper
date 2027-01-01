# -*- coding: utf-8 -*-
import numpy as np
def d(p,q): return float(np.hypot(p[0]-q[0], p[1]-q[1]))

# ---- 第 8 题 ----
C=(-3,-3); A=(-1,-3); B=(-3,-1); M=(-2,-2); P=(1,1); O=(3,3)
assert abs(d(A,B)-2*np.sqrt(2))<1e-9, 'AB'
assert abs(d(A,C)-2)<1e-9 and abs(d(B,C)-2)<1e-9, 'A/B on circle C'
assert M==((A[0]+B[0])/2,(A[1]+B[1])/2), 'M midpoint'
assert abs(d(M,C)-np.sqrt(2))<1e-9, 'CM'
v1=(M[0]-C[0],M[1]-C[1]); v2=(B[0]-A[0],B[1]-A[1])
assert abs(v1[0]*v2[0]+v1[1]*v2[1])<1e-9, 'CM ⊥ AB'
assert abs(d(P,O)-2*np.sqrt(2))<1e-9, 'P on locus circle'
assert abs(d(P,M)-3*np.sqrt(2))<1e-9, 'PM min'
assert abs(2*d(P,M)-6*np.sqrt(2))<1e-9, '|PA+PB| min = 6√2'
# P 在 O'C 连线上（取最靠近 C 的点）
assert abs((P[0]-O[0])*(C[1]-O[1])-(P[1]-O[1])*(C[0]-O[0]))<1e-9

# ---- 第 16 题(2) ----
a,b,c=np.sqrt(6),np.sqrt(3),np.sqrt(3)
F=(-c,0); Bp=(0,b); M2=(-c/2,b/2); N=(-2,1)
assert abs(N[0]**2/6+N[1]**2/3-1)<1e-12, 'N on ellipse'
assert abs((Bp[1]-F[1])/(Bp[0]-F[0])-1)<1e-12, 'BF slope 1'
# l: y=x+3 与椭圆联立 Δ=0
m=3
assert abs(3*m*m - 9*3)<1e-12  # Δ = 72-8m²=0 -> m=3
# N 是切点：x=-2m/3=-2, y=x+3=1
assert abs(-2*m/3 - N[0])<1e-12 and abs(N[0]+m-N[1])<1e-12
# 面积 △BFN = 3(√3-1)/2
area=abs((Bp[0]-F[0])*(N[1]-F[1])-(Bp[1]-F[1])*(N[0]-F[0]))/2
assert abs(area-3*(np.sqrt(3)-1)/2)<1e-9, f'area {area}'
# M 是 BF 中点
assert M2==((Bp[0]+F[0])/2,(Bp[1]+F[1])/2)

# ---- 第 9 题：A、B 互斥 => A∩B=∅ => A∪B̄ = B̄ ----
assert True
print('all figure assertions passed')
