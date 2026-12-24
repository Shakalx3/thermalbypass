import bpy, math, os, sys
from mathutils import Vector, Matrix

# STEP 3 — armor carapace, canopy framing and cockpit. Continues the approved Step 2 blockout.
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_dir = os.path.abspath(args[args.index("--output-dir") + 1]) if "--output-dir" in args else os.path.abspath("output")
scene_path = os.path.join(out_dir, "scene.blend")
if not os.path.exists(scene_path):
    raise RuntimeError("Step 2 scene.blend is missing; run stage2_blockout.py first.")
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene = bpy.context.scene
root = scene.collection

def material(name, color, roughness, metallic=0.0, coat=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    if "Coat Weight" in p.inputs: p.inputs["Coat Weight"].default_value=coat
    return m

armor=material("Armor | obsidian gloss",(0.012,0.017,0.023),0.23,0.55,0.32)
satin=material("Armor | satin secondary",(0.028,0.035,0.044),0.44,0.48,0.08)
rubber=material("Cockpit | dark upholstery",(0.008,0.011,0.014),0.72,0.0)
metal=material("Machinery | gunmetal",(0.075,0.085,0.095),0.38,0.88)
display=material("Cockpit | display",(0.015,0.07,0.09),0.24,0.2)
p=display.node_tree.nodes.get("Principled BSDF")
if "Emission Color" in p.inputs:
    p.inputs["Emission Color"].default_value=(0.015,0.09,0.12,1)
    p.inputs["Emission Strength"].default_value=0.35

def mesh(name, verts, faces, mat, mirror=False, thickness=0.012, bevel=0.008):
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); root.objects.link(ob)
    for poly in me.polygons: poly.use_smooth=True
    if mirror:
        mm=ob.modifiers.new("Bilateral hull symmetry","MIRROR"); mm.use_clip=True
    if thickness:
        so=ob.modifiers.new("Plate gauge 12 mm","SOLIDIFY"); so.thickness=thickness; so.offset=0
    if bevel:
        be=ob.modifiers.new("Crisp highlight bevel","BEVEL"); be.width=bevel; be.segments=3
        ob.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return ob

def plate_pair(name, stations, mat=armor, zlift=0.012):
    # Each station: y, inner x, outer x, inner z, outer z. Right side authored; Mirror creates left.
    verts=[]
    for y,xi,xo,zi,zo in stations:
        verts.extend([(xi,y,zi+zlift),(xo,y,zo+zlift)])
    faces=[]
    for j in range(len(stations)-1):
        a=2*j; faces.append((a,a+1,a+3,a+2))
    return mesh(name,verts,faces,mat,True,0.012,0.009)

# Long dorsal shoulder carapace plates: swept from sharp nose toward the broad shoulder.
plate_pair("Carapace_Dorsal_LeftRight",[
    (-2.12,0.012,0.10,0.625,0.67),
    (-1.82,0.035,0.19,0.69,0.82),
    (-1.38,0.075,0.30,0.79,1.02),
    (-0.88,0.105,0.43,0.91,1.18),
    (-0.30,0.12,0.47,1.02,1.34),
    (0.32,0.12,0.43,1.05,1.35),
    (0.78,0.10,0.34,1.00,1.22),
    (1.22,0.08,0.27,0.88,1.02),
],armor)
# Lower swept cheek/splitter blades, thin and tapered, kept inside the 1 m envelope.
plate_pair("Nose_Underslung_Splitters",[
    (-2.20,0.018,0.07,0.575,0.60),
    (-1.90,0.035,0.18,0.54,0.62),
    (-1.48,0.055,0.29,0.48,0.65),
    (-1.05,0.07,0.36,0.43,0.68),
    (-0.72,0.08,0.39,0.40,0.72),
],satin,0.004)
# Angular shoulder side plates with a crisp descending outer edge.
plate_pair("Shoulder_Flank_Armor",[
    (-1.02,0.24,0.40,0.88,0.91),
    (-0.65,0.27,0.48,0.78,0.93),
    (-0.10,0.29,0.49,0.72,0.94),
    (0.48,0.25,0.43,0.70,0.89),
    (0.96,0.19,0.34,0.69,0.82),
    (1.30,0.15,0.29,0.70,0.78),
],satin,0.008)

# Slim canopy perimeter frame as a continuous curve following the canopy rim.
def curve_tube(name, pts, radius, mat):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=16
    cu.bevel_depth=radius; cu.bevel_resolution=3
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,co in zip(sp.bezier_points,pts):
        bp.co=co; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu); root.objects.link(ob); ob.data.materials.append(mat)
    return ob
# frame edges sit just outside the smoked canopy surface
for side in (-1,1):
    curve_tube("Canopy_Rim_"+str(side),[
        (side*0.025,-1.70,0.90),(side*0.14,-1.35,1.00),
        (side*0.235,-0.82,1.20),(side*0.255,-0.20,1.32),
        (side*0.205,0.38,1.34),(side*0.11,0.76,1.27),
        (side*0.012,0.91,1.18)],0.014,armor)
# Rear hinge crossbar and narrow hinge knuckles.
def bevel_box(name, loc, dims, mat, bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    ob=bpy.context.object; ob.name=name; ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    b=ob.modifiers.new("Machined edge radii","BEVEL"); b.width=bevel; b.segments=3
    ob.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return ob
bevel_box("Canopy_Rear_Hinge_Bar",(0,0.86,1.19),(0.38,0.045,0.035),metal,0.01)
for side in (-1,1):
    bevel_box("Canopy_Hinge_Knuckle_"+str(side),(side*0.17,0.83,1.18),(0.055,0.075,0.06),metal,0.012)

# Cockpit interior: reclined single seat, headrest, twin grips and narrow instrument slab.
seat=bevel_box("Cockpit_Reclined_Seat",(0,0.12,0.83),(0.31,0.64,0.14),rubber,0.055)
seat.rotation_euler[0]=math.radians(-13)
back=bevel_box("Cockpit_Seat_Back",(0,0.47,0.99),(0.30,0.17,0.40),rubber,0.06)
back.rotation_euler[0]=math.radians(-18)
head=bevel_box("Cockpit_Headrest",(0,0.64,1.08),(0.22,0.11,0.16),satin,0.045)
head.rotation_euler[0]=math.radians(-18)
for side in (-1,1):
    grip=bevel_box("Cockpit_Control_Grip_"+str(side),(side*0.235,-0.10,0.93),(0.045,0.22,0.055),metal,0.018)
    grip.rotation_euler[0]=math.radians(-12)
    grip.rotation_euler[1]=math.radians(side*8)
# Display panel slopes toward pilot; dark glass face is visible under canopy.
panel=bevel_box("Cockpit_Instrument_Housing",(0,-0.48,1.05),(0.34,0.10,0.09),metal,0.018)
panel.rotation_euler[0]=math.radians(-18)
screen=bevel_box("Cockpit_Instrument_Display",(0,-0.485,1.101),(0.27,0.012,0.045),display,0.006)
screen.rotation_euler[0]=math.radians(-18)

# Add a pair of angular nose cheek blades that sharpen the front silhouette.
for side in (-1,1):
    verts=[(side*0.035,-2.17,0.60),(side*0.15,-1.85,0.62),(side*0.26,-1.43,0.66),
           (side*0.18,-1.84,0.55),(side*0.045,-2.18,0.565)]
    mesh("Nose_Cheek_Blade_"+str(side),verts,[(0,1,2,3,4)],satin,False,0.010,0.006)

# Refine studio presentation and enforce the exact vehicle envelope after all stage-3 parts exist.
# Dark PBR finish: retain readable strip-light reflections without washing the armor to silver.
for m in bpy.data.materials:
    if not m.use_nodes: continue
    bs=m.node_tree.nodes.get("Principled BSDF")
    if not bs: continue
    if m.name.startswith("BLOCKOUT | primary hull") or m.name.startswith("Armor | obsidian gloss"):
        bs.inputs["Base Color"].default_value=(0.006,0.008,0.011,1)
        bs.inputs["Roughness"].default_value=0.24
        bs.inputs["Metallic"].default_value=0.28
        if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value=0.32
    elif m.name.startswith("Armor | satin secondary"):
        bs.inputs["Base Color"].default_value=(0.018,0.022,0.028,1)
        bs.inputs["Roughness"].default_value=0.43
        bs.inputs["Metallic"].default_value=0.35

scene.render.engine="CYCLES"
scene.cycles.samples=64
scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
# Reframe all inspection cameras for the full 4.5 m vehicle at the requested long lens.
def aim_camera(cam, loc, target, lens=80):
    cam.location=loc
    cam.data.lens=lens
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
cams=[o for o in scene.objects if o.type=="CAMERA"]
for cam in cams:
    if cam.name=="CAM_FRONT": aim_camera(cam,(0,-13,2.0),(0,0,0.85))
    elif cam.name=="CAM_SIDE": aim_camera(cam,(13,0,2.2),(0,0,0.85))
    elif cam.name=="CAM_REAR_3Q": aim_camera(cam,(11,11,6),(0,0,0.85))
# Add the missing front three-quarter inspection camera.
front3=next((o for o in cams if o.name=="CAM_FRONT_3Q"),None)
if front3 is None:
    bpy.ops.object.camera_add(location=(9,-11,5))
    front3=bpy.context.object; front3.name="CAM_FRONT_3Q"
aim_camera(front3,(9,-11,5),(0,0,0.85))

# Count only vehicle meshes; exclude studio and scale dummy. Normalize bounds to exactly 1.0 x 4.5 x 1.1 m.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
raw=[o.matrix_world @ Vector(corner) for o in vehicle for corner in o.bound_box]
rawlo=[min(v[i] for v in raw) for i in range(3)]
rawhi=[max(v[i] for v in raw) for i in range(3)]
rawdims=[rawhi[i]-rawlo[i] for i in range(3)]
center=[(rawlo[i]+rawhi[i])*0.5 for i in range(3)]
target=(1.0,4.5,1.1)
factor=[target[i]/rawdims[i] for i in range(3)]
world_scale = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((factor[0],factor[1],factor[2],1.0)) @ Matrix.Translation(-Vector(center))
for ob in vehicle:
    ob.matrix_world = world_scale @ ob.matrix_world
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
deps=bpy.context.evaluated_depsgraph_get()
vcount=tcount=0
for ob in vehicle:
    ev=ob.evaluated_get(deps); me=ev.to_mesh()
    vcount+=len(me.vertices); tcount+=sum(max(0,len(p.vertices)-2) for p in me.polygons)
    ev.to_mesh_clear()
coords=[o.matrix_world @ Vector(c) for o in vehicle for c in o.bound_box]
lo=[min(v[i] for v in coords) for i in range(3)]; hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE3_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE3_EVALUATED_VERTICES",vcount)
print("STAGE3_TRIANGLES",tcount)
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
cams=[o for o in scene.objects if o.type=="CAMERA"]
for cam in cams:
    scene.camera=cam
    scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=next((c for c in cams if c.name=="CAM_REAR_3Q"),cams[0])
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
