# Quick script to calculate the beam heading
# with respect to true north
#
# Values are taken for the NuMI target and for Minos FD
# but you can edit this to get your own 

import math

# Setup the Beam direction points
tgt = (41.83196992330077, -88.26553016636385, 158.074)   # NuMI target, ellipsoidal h (m)
fd = (47.820267, -92.241412, -248.4)                     # MINOS FD, NAD83 ellipsoidal h (m)

#
# First set the WGS84 parameters
A, F = 6378137.0, 1 / 298.257223563          # WGS84
E2 = F * (2 - F)

#
# Now convert to Earth Center Fixed cartesian coord from lat and long
def ecef(lat, lon, h):
    phi, l = math.radians(lat), math.radians(lon)
    n = A / math.sqrt(1 - E2 * math.sin(phi) ** 2)
    return ((n + h) * math.cos(phi) * math.cos(l),
            (n + h) * math.cos(phi) * math.sin(l),
            (n * (1 - E2) + h) * math.sin(phi))

#
# Next compute the local azimuth
def az_el(lat, lon, d):
    p, l = math.radians(lat), math.radians(lon)
    e = (-math.sin(l), math.cos(l), 0.0)
    n = (-math.sin(p) * math.cos(l), -math.sin(p) * math.sin(l), math.cos(p))
    u = (math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p))
    de, dn, du = (sum(a * b for a, b in zip(d, v)) for v in (e, n, u))
    return math.degrees(math.atan2(de, dn)) % 360, math.degrees(math.atan2(du, math.hypot(de, dn)))

# Beam Dir
d = tuple(y - x for x, y in zip(ecef(*tgt), ecef(*fd)))

#
# Now take the projects of the beam direction to the local azimuth
print("L      = %.1f m" % math.sqrt(sum(c * c for c in d)))
print("target: az %.4f  el %.4f" % az_el(tgt[0], tgt[1], d))
print("Soudan: az %.4f  el %.4f" % az_el(fd[0], fd[1], d))
