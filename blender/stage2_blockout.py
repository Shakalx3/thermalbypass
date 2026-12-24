import bpy, math, os, sys
from mathutils import Vector

# STEP 2 — clean-room blockout. All dimensions in metres.
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_dir = os.path.abspath(args[args.index("--output-dir") + 1]) if "--output-dir" in args else os.path.abspath("output")
os.makedirs(out_dir, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    pass
for col in list(bpy.data.collections):
    if col.name != "Collection":
        bpy.data.collections.remove(col)
root = bpy.context.scene.collection

def mat(name, color, rough=0.35, metallic=0.0, emission=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    if emission:
        p.inputs["Emission Color"].default_value = (*emission, 1)
        p.inputs["Emission Strength"].default_value = 1.0
    return m

armor = mat("BLOCKOUT | primary hull", (0.035,0.045,0.055), 0.32, 0.45)
glass = mat("BLOCKOUT | canopy", (0.012,0.035,0.05), 0.18, 0.25)
metal = mat("BLOCKOUT | engines", (0.09,0.10,0.115), 0.42, 0.8)
dummy_mat = mat("BLOCKOUT | scale dummy", (0.65,0.28,0.12), 0.7)

def mesh_obj(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name + "Mesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    root.objects.link(ob)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob

# Hull loft: nose at -Y, tail at +Y. Cross-sections are deliberately sparse blockout guides.
# Each section: y, half-width, lower-z, upper-z.
sections = [
    (-2.25, 0.025, 0.56, 0.61),
    (-1.95, 0.16, 0.43, 0.79),
    (-1.45, 0.30, 0.34, 1.02),
    (-1.05, 0.43, 0.31, 1.18),
    (-0.45, 0.49, 0.30, 1.35),
    ( 0.20, 0.47, 0.30, 1.40),
    ( 0.80, 0.36, 0.31, 1.28),
    ( 1.30, 0.30, 0.32, 1.05),
    ( 1.72, 0.28, 0.34, 0.88),
]
# 8-point faceted cross-section, lofted with quad strips.
ring_profile = [(-1,0),(-0.72,-0.55),(0,-0.78),(0.72,-0.55),(1,0),(0.72,0.55),(0,0.78),(-0.72,0.55)]
verts=[]
for y,w,zlo,zhi in sections:
    zmid=(zlo+zhi)*0.5
    halfh=(zhi-zlo)*0.5
    for px,pz in ring_profile:
        verts.append((px*w, y, zmid+pz*halfh))
faces=[]
n=len(ring_profile)
for j in range(len(sections)-1):
    for i in range(n):
        a=j*n+i; b=j*n+(i+1)%n
        c=(j+1)*n+(i+1)%n; d=(j+1)*n+i
        faces.append((a,b,c,d))
faces.append(tuple(range(n-1,-1,-1)))
faces.append(tuple((len(sections)-1)*n+i for i in range(n)))
hull=mesh_obj("Hull_Blockout_Loft", verts, faces, armor)
hull["stage"]="2_blockout"
# Catmull-Clark preview only, restrained to preserve the measured envelope.
sub=hull.modifiers.new("Blockout smoothing","SUBSURF"); sub.levels=2; sub.render_levels=2

# Canopy placeholder, elongated teardrop loft using elliptical rings.
canopy_sections=[
    (-1.72,0.035,0.82,0.88),(-1.35,0.16,0.82,1.00),
    (-0.85,0.245,0.88,1.19),(-0.25,0.27,0.96,1.31),
    (0.30,0.22,1.02,1.34),(0.72,0.12,1.04,1.29),(0.92,0.015,1.05,1.17)
]
cv=[]; cf=[]; sides=12
for y,w,zlo,zhi in canopy_sections:
    zm=(zlo+zhi)/2; hh=(zhi-zlo)/2
    for i in range(sides):
        a=2*math.pi*i/sides
        cv.append((math.cos(a)*w,y,zm+math.sin(a)*hh))
for j in range(len(canopy_sections)-1):
    for i in range(sides):
        cf.append((j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i))
cf.extend([tuple(range(sides-1,-1,-1)),tuple((len(canopy_sections)-1)*sides+i for i in range(sides))])
can=mesh_obj("Canopy_Blockout",cv,cf,glass)
cs=can.modifiers.new("Canopy smoothing","SUBSURF"); cs.levels=2; cs.render_levels=2

# Four engine envelopes, 2x2, aligned parallel to the hull.
def cylinder_between(name, radius, depth, loc, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=loc, rotation=(math.pi/2,0,0))
    ob=bpy.context.object; ob.name=name; ob.data.materials.append(material)
    for p in ob.data.polygons: p.use_smooth=True
    bevel=ob.modifiers.new("Blockout edge softening","BEVEL"); bevel.width=0.025; bevel.segments=2
    ob.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return ob
for ix,x in enumerate((-0.22,0.22)):
    for iz,z in enumerate((0.55,0.93)):
        cylinder_between(f"Engine_Blockout_X{ix}_Z{iz}",0.19,1.20,(x,1.65,z),metal)

# Mechanical waist mass, intentionally simple placeholders for silhouette review.
def block(name, loc, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob=bpy.context.object; ob.name=name; ob.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    b=ob.modifiers.new("Soft blockout edges","BEVEL"); b.width=bevel; b.segments=3
    ob.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return ob
block("Waist_Machinery_Blockout",(0,1.02,0.73),(0.52,0.48,0.42),metal,0.05)
block("Tail_Spoiler_Blockout",(0,1.88,1.12),(0.82,0.42,0.12),armor,0.035)
block("Rear_Vent_Blockout",(0,2.02,0.76),(0.20,0.08,0.12),glass,0.015)

# Scale dummy in a dedicated non-rendering collection. 1.80 m, reclined, feet-forward.
dummy_col=bpy.data.collections.new("REFERENCE_ONLY_DUMMY")
root.children.link(dummy_col)
def dummy_ellipsoid(name, loc, scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=loc)
    ob=bpy.context.object; ob.name=name; ob.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(dummy_mat)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    dummy_col.objects.link(ob)
    ob.hide_render=True
    ob.hide_set(True)
    return ob
# Pilot lies along Y; feet at nose (-Y), head at rear (+Y).
dummy_ellipsoid("Dummy_Torso",(0,-0.02,0.86),(0.20,0.43,0.13))
dummy_ellipsoid("Dummy_Head",(0,0.58,0.98),(0.12,0.13,0.13))
for s in (-1,1):
    dummy_ellipsoid(f"Dummy_Leg_{s}",(s*0.09,-0.70,0.77),(0.075,0.48,0.085))
    dummy_ellipsoid(f"Dummy_Arm_{s}",(s*0.24,0.10,0.90),(0.055,0.32,0.06))

# Studio floor and neutral preview lighting.
floor_mat=mat("Studio floor",(0.78,0.76,0.72),0.8,0.0)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,0))
floor=bpy.context.object; floor.name="Studio_Floor"; floor.data.materials.append(floor_mat)

def camera(name, loc, target, lens=80):
    bpy.ops.object.camera_add(location=loc)
    cam=bpy.context.object; cam.name=name; cam.data.lens=lens
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    return cam
cams=[
    camera("CAM_FRONT",(0,-8,1.0),(0,0,0.85)),
    camera("CAM_SIDE",(7,0,1.3),(0,0,0.85)),
    camera("CAM_REAR_3Q",(5,6,3.0),(0,0,0.8)),
]
scene=bpy.context.scene
scene.camera=cams[2]
for name,loc,power,size in [
    ("Key_Softbox",(0,-2,7),1100,5.0),
    ("Side_Strip_L",(4,0,3),850,4.0),
    ("Side_Strip_R",(-4,1,3),850,4.0),
    ("Rear_Rim",(0,4,4),900,3.0)]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l=bpy.context.object; l.name=name; l.data.energy=power; l.data.shape="RECTANGLE"; l.data.size=size; l.data.size_y=1.0
    l.rotation_euler=(Vector((0,0,0.8))-l.location).to_track_quat("-Z","Y").to_euler()

scene.render.engine="CYCLES"
scene.cycles.samples=32
scene.cycles.use_denoising=False  # Ubuntu Blender build has no OpenImageDenoiser
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.render.image_settings.file_format="PNG"
scene.world.color=(0.8,0.8,0.8)

# Exact evaluated bounds and counts for vehicle objects only; dummy and studio excluded.
bpy.context.view_layer.update()
vehicle_objs=[o for o in scene.objects if o.type=="MESH" and o.name not in {"Studio_Floor"} and not o.name.startswith("Dummy_")]
# Scale the complete blockout to the exact requested envelope, about its measured centre.
raw_coords=[o.matrix_world @ Vector(corner) for o in vehicle_objs for corner in o.bound_box]
raw_min=[min(v[i] for v in raw_coords) for i in range(3)]
raw_max=[max(v[i] for v in raw_coords) for i in range(3)]
raw_dims=[raw_max[i]-raw_min[i] for i in range(3)]
target_dims=(1.0,4.5,1.1)  # X width, Y length, Z height
factors=[target_dims[i]/raw_dims[i] for i in range(3)]
centres=[(raw_min[i]+raw_max[i])*0.5 for i in range(3)]
for ob in vehicle_objs:
    for i,axis in enumerate(("x","y","z")):
        setattr(ob.location, axis, centres[i] + (getattr(ob.location,axis)-centres[i])*factors[i])
        setattr(ob.scale, axis, getattr(ob.scale,axis)*factors[i])
bpy.context.view_layer.update()
coords=[o.matrix_world @ Vector(corner) for o in vehicle_objs for corner in o.bound_box]
mins=[min(v[i] for v in coords) for i in range(3)]
maxs=[max(v[i] for v in coords) for i in range(3)]
dims=[maxs[i]-mins[i] for i in range(3)]
deps=bpy.context.evaluated_depsgraph_get()
verts_count=0; tris_count=0
for o in vehicle_objs:
    ev=o.evaluated_get(deps); me=ev.to_mesh()
    verts_count += len(me.vertices)
    tris_count += sum(max(0,len(p.vertices)-2) for p in me.polygons)
    ev.to_mesh_clear()
print("STAGE2_BOUNDS_M", {"X":dims[0],"Y":dims[1],"Z":dims[2],"min":mins,"max":maxs})
print("STAGE2_EVALUATED_VERTICES",verts_count)
print("STAGE2_TRIANGLES",tris_count)

# Save .blend and render three inspection views.
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir,"scene.blend"))
for cam in cams:
    scene.camera=cam
    scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
# Main preview expected by workflow.
scene.camera=cams[2]
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
