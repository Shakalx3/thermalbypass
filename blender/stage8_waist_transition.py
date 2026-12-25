import bpy, math, os, sys
from mathutils import Vector

# STEP 8 — sculpt a tapered waist between the cockpit shell and raised engine cluster.
# This stage starts from the approved stage-7 scene and adds only new Blender-authored geometry.
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out_dir=os.path.abspath(args[args.index("--output-dir")+1]) if "--output-dir" in args else os.path.abspath("output")
scene_path=os.path.join(out_dir,"scene.blend")
if not os.path.exists(scene_path): raise RuntimeError("Stage 7 scene.blend missing")
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene=bpy.context.scene
root=scene.collection

def mat(name,color,rough,metallic=0.0,coat=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metallic
    if "Coat Weight" in p.inputs:p.inputs["Coat Weight"].default_value=coat
    return m

armor=mat("Waist | flowing obsidian armor",(0.007,0.010,0.014),0.24,0.48,0.30)
satin=mat("Waist | satin graphite panels",(0.018,0.023,0.030),0.43,0.42,0.10)
shadow=mat("Waist | deep recessed channels",(0.002,0.004,0.006),0.55,0.28)
gun=mat("Waist | structural titanium",(0.055,0.067,0.078),0.36,0.9)
steel=mat("Waist | machined edge highlights",(0.16,0.19,0.22),0.28,0.95)
rubber=mat("Waist | flexible black elastomer",(0.006,0.008,0.010),0.76,0.0)

def plate(name,stations,material,mirror=True,thickness=0.012,bevel=0.006):
    # Right-hand side loft. Each station: y, inner-x, outer-x, inner-z, outer-z.
    verts=[]
    for y,xi,xo,zi,zo in stations:
        verts.extend([(xi,y,zi),(xo,y,zo)])
    faces=[]
    for i in range(len(stations)-1):
        a=2*i; faces.append((a,a+1,a+3,a+2))
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],faces); me.materials.append(material); me.update()
    ob=bpy.data.objects.new(name,me); root.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    if mirror:
        mm=ob.modifiers.new("Bilateral waist symmetry","MIRROR"); mm.use_clip=True
    if thickness:
        so=ob.modifiers.new("Stamped armor thickness","SOLIDIFY"); so.thickness=thickness; so.offset=0
    if bevel:
        be=ob.modifiers.new("Flowing armor edge bevel","BEVEL"); be.width=bevel; be.segments=3
        ob.modifiers.new("Weighted highlight normals","WEIGHTED_NORMAL")
    return ob

def tube(name,points,radius,material,cyclic=False):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=18
    cu.bevel_depth=radius; cu.bevel_resolution=4
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(points)-1)
    for bp,pt in zip(sp.bezier_points,points):
        bp.co=pt; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    sp.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,cu); root.objects.link(ob); ob.data.materials.append(material)
    return ob

def beam(name,a,b,radius,material):
    a=Vector(a); b=Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=radius,depth=d.length,location=(a+b)*0.5)
    ob=bpy.context.object; ob.name=name
    ob.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    be=ob.modifiers.new("Rod edge break","BEVEL"); be.width=min(radius*0.25,0.004); be.segments=2
    ob.modifiers.new("Rod weighted normals","WEIGHTED_NORMAL")
    return ob

# The waist is pinched behind the canopy and then fans back out into the four nacelles.
# Paired upper shoulder ribbons preserve a continuous silhouette while leaving the centre open.
plate("Waist_Upper_Flowing_Shoulder",[
 (0.48,0.16,0.34,0.91,1.00),
 (0.70,0.15,0.32,0.88,0.98),
 (0.94,0.13,0.27,0.83,0.93),
 (1.16,0.13,0.29,0.82,0.94),
 (1.39,0.16,0.36,0.86,1.00),
 (1.62,0.18,0.42,0.91,1.04)],armor,True,0.014,0.008)

# Lower side skirts echo the upper sweep; their gap exposes actuators, ducts and gearbox.
plate("Waist_Lower_Swept_Skirt",[
 (0.53,0.18,0.35,0.62,0.66),
 (0.76,0.17,0.33,0.58,0.64),
 (1.00,0.15,0.29,0.55,0.61),
 (1.23,0.16,0.32,0.57,0.64),
 (1.48,0.18,0.38,0.61,0.69),
 (1.66,0.19,0.42,0.64,0.73)],satin,True,0.012,0.007)

# Narrow recessed channels and bright edge rails make the waist read as layered armour, not a tube.
for side in (-1,1):
    tube("Waist_Upper_Seam_"+str(side),[
      (side*0.31,0.57,0.986),(side*0.29,0.82,0.955),
      (side*0.245,1.04,0.900),(side*0.27,1.29,0.930),
      (side*0.35,1.55,0.995)],0.004,shadow)
    tube("Waist_Outer_Highlight_"+str(side),[
      (side*0.345,0.52,0.91),(side*0.33,0.78,0.88),
      (side*0.285,1.02,0.83),(side*0.31,1.30,0.86),
      (side*0.385,1.60,0.91)],0.005,steel)
    tube("Waist_Lower_Seam_"+str(side),[
      (side*0.34,0.58,0.655),(side*0.32,0.84,0.635),
      (side*0.28,1.08,0.600),(side*0.31,1.34,0.64),
      (side*0.40,1.62,0.72)],0.0035,shadow)

# Structural cross-members and paired diagonal braces visually tie the narrow waist to engine mounts.
for i,y in enumerate((0.72,1.02,1.32,1.55)):
    z=0.77 if i in (1,2) else 0.80
    beam("Waist_Cross_Tie_"+str(i),(-0.25,y,z),(0.25,y,z),0.014,gun)
for side in (-1,1):
    beam("Waist_Forward_Load_Brace_"+str(side),(side*0.16,0.67,0.70),(side*0.34,1.20,0.91),0.022,steel)
    beam("Waist_Aft_Load_Brace_"+str(side),(side*0.34,1.20,0.91),(side*0.39,1.58,0.68),0.020,gun)

# Four controlled service runs follow the body axis and disappear into the engine feed ducts.
for side in (-1,1):
    tube("Waist_Main_Hydraulic_Run_"+str(side),[
      (side*0.17,0.66,0.72),(side*0.24,0.86,0.69),
      (side*0.29,1.08,0.74),(side*0.32,1.31,0.82),
      (side*0.28,1.52,0.89)],0.018,rubber)
    tube("Waist_Secondary_Coolant_Run_"+str(side),[
      (side*0.20,0.65,0.86),(side*0.31,0.84,0.91),
      (side*0.34,1.06,0.88),(side*0.34,1.28,0.94),
      (side*0.29,1.48,0.96)],0.012,gun)

# Small segmented ventral keel plates bridge the underbody without closing the machinery bay.
plate("Waist_Central_Ventral_Keel",[
 (0.66,0.015,0.12,0.49,0.55),
 (0.88,0.015,0.13,0.48,0.55),
 (1.10,0.015,0.14,0.49,0.56),
 (1.34,0.015,0.16,0.52,0.60),
 (1.56,0.015,0.17,0.56,0.64)],shadow,True,0.010,0.005)

# Convert newly authored curves so final evaluated geometry count is explicit.
new_curves=[o for o in scene.objects if o.type=="CURVE" and o.name.startswith(("Waist_Upper_Seam","Waist_Outer_Highlight","Waist_Lower_Seam","Waist_Main_Hydraulic","Waist_Secondary_Coolant"))]
bpy.ops.object.select_all(action="DESELECT")
for ob in new_curves:ob.select_set(True)
if new_curves:
    bpy.context.view_layer.objects.active=new_curves[0]
    bpy.ops.object.convert(target="MESH")

# Check vehicle bounds and evaluated topology. Keep every added surface inside the established envelope.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
deps=bpy.context.evaluated_depsgraph_get(); vc=tc=0
for ob in vehicle:
    ev=ob.evaluated_get(deps); me=ev.to_mesh()
    vc+=len(me.vertices); tc+=sum(max(0,len(p.vertices)-2) for p in me.polygons)
    ev.to_mesh_clear()
coords=[o.matrix_world @ Vector(c) for o in vehicle for c in o.bound_box]
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE8_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE8_EVALUATED_VERTICES",vc)
print("STAGE8_TRIANGLES",tc)
if vc>=100000: raise RuntimeError(f"Vertex budget exceeded: {vc}")
if any(abs(dims[i]-(1.0,4.5,1.1)[i])>0.015 for i in range(3)):
    raise RuntimeError(f"Stage 8 envelope drifted: {dims}")

# Preview all inspection cameras for approval.
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
scene.render.engine="CYCLES"; scene.cycles.samples=64; scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam
    scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_REAR_3Q") or bpy.data.objects.get("CAM_FRONT_3Q")
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
