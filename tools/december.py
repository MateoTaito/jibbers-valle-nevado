"""Correcciones c_1218. Registro de las capturas sobre la máscara de 2.0."""
from copy import deepcopy
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from shapely import get_coordinates, union_all, points, distance
from shapely.geometry import LineString, Point, Polygon
from sector import smoothstep

# Dos filas afines por recorte: píxeles u,v -> X,Z locales en metros.
REGISTRATION = {
    "Andes_base": [1.1363,-.027,-361,-.087,-1.148,939],
    "Andes_top": [.559,.1067,-588,.1164,-.5637,2391],
    "CaminoBajo": [1.46,.02,-264,-.145,-1.43,1607],
    "Embalse_base": [1.526,.364,212,.387,-1.54,2392],
    "Gongola_top": [.5925,-.029,-221,.039,-.5785,582],
    "Inca_base": [1.137,.581,-185,.57,-1.101,2800],
    "Inca_top": [1.15,.62,-990,.62,-1.15,3596],
    "Mirador_base": [.391,-.0224,-202,-.051,-.395,241],
    "Mirador_top": [1,-.054,-96,-.0795,-.941,1795],
    "Momia": [1.31,.207,-712,.207,-1.31,2303],
    "Prado_base": [.6001,-.044,-509,-.037,-.586,-112],
    "Vaiven_base": [.7152,-.0379,-237,-.106,-.7201,111],
    "trespuntas_base": [1.569,.336,204,.354,-1.568,2632],
    "vaiven_top": [1.556,.338,-87,.234,-1.49,571],
}


def project(key, uv):
    return np.c_[uv, np.ones(len(uv))] @ np.reshape(REGISTRATION[key], (2,3)).T


def configure(s):
    assert set(s["c_1218"]) == set(REGISTRATION)
    s["extra_snow"], s["red"], s["extra_benches"] = [], [], []
    for key, edit in s["c_1218"].items():
        for color, field in [("green","extra_snow"),("red","red")]:
            for uv in edit.get(color, []):
                s[field].append(Polygon(project(key, uv)).buffer(3.2 if color=="red" else 1))
        for width, uv in edit.get("lanes", []):
            line = LineString(project(key, uv))
            s["extra_snow"].append(line.buffer(width/2))
            s["extra_benches"].append((line,width))
    # Close the two ends on the surveyed La Oficina and Camino Alto axes.
    link = LineString([[-679,3479],[-630,3412],[-587,3341],[-586,3338]])
    s["extra_snow"].append(link.buffer(12))
    s["extra_benches"].append((link,24))
    s["reference"] = ["resources/Correcciones/c_1218/Correction_"+k+".png" for k in REGISTRATION]
    # La flecha de Vaivén desplaza el embarque. Conservar la referencia DTM.
    s["lift_edits"]["Vaivén"]["base_xz"] = [-158,-51]
    name = "Arrastre Andes"
    s["lift_edits"][name] = dict(manual=True,base_xz=[-300,624],top_xz=[-303,693])
    s["include_lifts"].append(name)
    s["station_exits"][name] = dict(path_xz=[[-292,690],[-289,658],[-285,638]],width_m=12)
    s["summits"][name] = [5,*s["station_exits"][name]["path_xz"]]
    s["exit_speeds_mps"][name] = 5
    # Reubicar los ejes afectados por las exclusiones, incluidos sus postes.
    for r in s["pistes"]:
        if r["name"] == "Polka":
            r["path_xz"] = [[-253,132],[-277,47],[-302,-45],[-343,-130],[-361,-204],
                            [-356,-238],[-342,-311],[-330,-365],[-314,-411],[-340,-413],
                            [-395,-388],[-433,-375],[-490,-393]]
        if r["id"] == 294739788:
            r["replace"].update({"8":[-112,-64],"9":[-112,-111],"10":[-119,-159],
                                 "11":[-129,-237],"12":[-148,-260]})
        if r["name"] == "Lazo":
            r["path_xz"] = [[-391,2233],[-397,2261],[-402,2306],[-407,2359],*r["path_xz"][5:]]
    style = s["building_style"]
    for k,v in style.items():
        if isinstance(v,str):
            style[k] = v.replace("nevado-20_", "nevado-21_")
    s["piste_markings"]["version"] = "2.1"
    zones = s["building_zones"]
    hotel = zones[1]["buildings"]
    for i, label in enumerate(["Residencia poniente","Torre sur","Residencia oriente"]):
        hotel.append(dict(deepcopy(hotel[i]), name=label))
    huts = [dict(zones[3]["buildings"][0],name="Refugio "+label)
            for label in ("Candonga","Andes","Mirador")]
    zones.append(dict(name="Cotas de servicio",buildings=huts))
    centers = [[-184,646],[56,-79],[115,-81],[189,-79],[48,-121],[110,-127],[186,-122],
               [-223,-456],[-266,-411],[-370,2375],[53,1434],[1667,3505],
               [-266,590],[-431,2286],[108,1554]]
    for b,pos in zip((b for zone in zones for b in zone["buildings"]), centers,strict=True):
        b.update(scale=2,center_xz=pos)


def pipe(t, powder, routes):
    # El cauce discurre entre Camino Bajo y el enlace nuevo. Preservar los ejes.
    axis = LineString([[-214,1390],[-184,1310],[-162,1200],[-149,1110],
                       [-169,1030],[-207,973],[-248,920]])
    s = np.linspace(0,axis.length,int(axis.length)+1)
    c = gaussian_filter1d(get_coordinates(axis.interpolate(s)),12,axis=0,mode="nearest")
    region,x,z = t.patch(axis,31)
    xy = np.stack(np.broadcast_arrays(x,z),-1)
    d,idx = cKDTree(c).query(xy)
    tangent = np.gradient(c,axis=0)
    side = np.sign(np.sum((xy-c[idx])*tangent[idx][...,::-1]*[1,-1],axis=-1))
    u = s[idx]
    fade = smoothstep(u/42)*smoothstep((s[-1]-u)/42)*(1-smoothstep((d-17)/12))
    for line,width in routes:
        if axis.distance(line) < 45:
            dist = distance(line,points(xy))
            fade *= smoothstep((dist-.36*width)/7)
    shape = -3.4*np.exp(-(d/10)**2)+1.7*np.exp(-((d-16)/5)**2)
    for k,lip in enumerate((95,211,340,438)):
        shape += 2.4*np.exp(-((u-lip)/8)**2-((side*d-(-1)**k*11)/6)**2)
    t.h[region] += fade*shape
    powder[region] *= 1-.80*fade
    return dict(axis_xz=list(axis.coords),length_m=round(axis.length,1),lips_m=[95,211,340,438])


def sculpt(t,powder,s,routes,records,lifts):
    from buildings_v2 import _Draft, _extras_for
    footprints = []
    for zone in s["building_zones"]:
        for b in zone["buildings"]:
            draft = _Draft(t,powder,b,s["building_style"],{})
            poly = draft._world_footprint([(0,0,draft.W,draft.D)]+_extras_for(draft.kind,b,draft))
            footprints.append(poly)
            region,x,z = t.patch(poly,10)
            w = 1-smoothstep(distance(poly,points(x,z))/7)
            h = t.h[region]
            level = t.height(*b["center_xz"])
            h += w*(level-h)*.90
            powder[region] *= 1-w
    channel = pipe(t,powder,routes)
    blocked = union_all(footprints + [Polygon(s["snowpark"]["grade_area_xz"]),
                         LineString(channel["axis_xz"]).buffer(24)] +
                        [l.line.buffer(10) for l in lifts] +
                        [LineString(a["path_xz"]).buffer(12) for a in s["station_exits"].values()])
    jumps = []
    for (line,width),record in zip(routes,records):
        name = record["name"]
        if sum(j["name"]==name for j in jumps) >= 2:
            continue
        best = None
        for u in np.arange(32,line.length-32,9):
            centre = np.array(line.interpolate(u).coords[0])
            f = np.subtract(line.interpolate(u+5).coords[0],line.interpolate(u-5).coords[0])
            f /= np.linalg.norm(f)
            for sign in (1,-1):
                p = centre+sign*f[::-1]*[1,-1]*(width/2+.6)
                lane = LineString([p-12*f,p+20*f])
                if blocked.distance(lane)<5 or any(l!=line and l.distance(lane)<w/2+3 for l,w in routes):
                    continue
                if any(Point(j["xz"]).distance(lane)<28 for j in jumps):
                    continue
                heights = [t.height(*(p+i*f)) for i in (-12,0,10,20)]
                if not all(a>b for a,b in zip(heights,heights[1:])):
                    continue
                score = abs(heights[0]-heights[-1]-7)+abs(u/line.length-.55)
                if best is None or score < best[0]:
                    best = score,p,f
        if best is None:
            continue
        _,p,f = best
        region,x,z = t.patch(Point(p),18)
        u = (x-p[0])*f[0]+(z-p[1])*f[1]
        v = (x-p[0])*f[1]-(z-p[1])*f[0]
        height = 1.5+.15*(len(jumps)%4)
        bump = smoothstep((u+8)/8)**2*(1-smoothstep(u/5))*(1-smoothstep(abs(v)/5))
        t.h[region] += height*bump
        jumps.append(dict(name=name,xz=p.tolist(),height_m=height,forward=f.tolist()))
    s["side_jumps"] = jumps
    for name in {r["name"] for r in records}:
        if not 1 <= sum(j["name"] == name for j in jumps) <= 2:
            raise ValueError("Revisar saltos naturales: "+name)
    return dict(halfpipe=channel,side_jumps=jumps,green=len(s["extra_snow"]),red=len(s["red"]))
