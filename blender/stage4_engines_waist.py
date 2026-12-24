import bpy, math, os, sys
from mathutils import Vector

# STEP 4 — replace primitive engine placeholders with integrated thruster assemblies
# and rebuild the exposed waist as functional layered machinery.
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out_dir=os.path.abspath(args[args.index("--output-dir")+1]) if "--output-dir" in args else os.path.abspath("output")
scene_path=os.path.join(out_dir,"scene.blend")
if not os.path.exists(scene_path): raise RuntimeError("Stage 3 scene.blend missing")
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene=bpy.context.scene
root=scene.collection

def mat(name,color,rough,metallic=0.0,emission=None,strength=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metallic
    if emission and "Emission Color" in p.inputs:
        p.inputs["Emission Color"].default_value=(*emission,1)
        p.inputs["Emission Strength"].default_value=strength
    return m

gun=mat("Machinery | titanium gunmetal",(0.045,0.055,0.067),0.34,0.92)
dark=mat("Machinery | carbon ceramic",(0.008,0.011,0.015),0.48,0.35)
steel=mat("Machinery | machined edges",(0.16,0.19,0.22),0.27,0.95)
heat=mat("Engine | heat stained alloy",(0.12,0.055,0.026),0.31,0.88)
inner=mat("Engine | nozzle shadow",(0.003,0.005,0.008),0.5,0.55)
glow=mat("Engine | restrained plasma",(0.22,0.025,0.004),0.28,0.25,(1.0,0.055,0.008),2.0)
ventglow=mat("Tail | amber vent",(0.35,0.075,0.008),0.3,0.2,(1.0,0.12,0.012),1.6)
rubber=mat("Hoses | black elastomer",(0.006,0.008,0.01),0.78,0.0)

# Remove the four plain engine cylinders and blockout waist/tail placeholders.
for name in ["Engine_Blockout_X0_Z0","Engine_Blockout_X0_Z1","Engine_Blockout_X1_Z0","Engine_Blockout_X1_Z1",
             "Waist_Machinery_Blockout","Tail_Spoiler_Blockout","Rear_Vent_Blockout"]:
    ob=bpy.data.objects.get(name)
    if ob: bpy.data.objects.remove(ob,do_unlink=True)

def cylinder(name,loc,radius,depth,material,verts=48,bevel=0.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,
        end_fill_type="NGON",location=loc,rotation=(math.pi/2,0,0))
    ob=bpy.context.object; ob.name=name; ob.data.materials.append(material)
    for p in ob.data.polygons: p.use_smooth=(len(p.vertices)==4)
    if bevel:
        b=ob.modifiers.new("Turned edge radii","BEVEL"); b.width=bevel; b.segments=3
        ob.modifiers.new("Weighted machined normals","WEIGHTED_NORMAL")
    return ob

def torus_y(name,x,y,z,major,minor,material):
    bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=12,location=(x,y,z),
        major_radius=major,minor_radius=minor,rotation=(math.pi/2,0,0))
    ob=bpy.context.object; ob.name=name; ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def box(name,loc,dims,material,bevel=0.012,rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rotation)
    ob=bpy.context.object; ob.name=name; ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(material)
    if bevel:
        b=ob.modifiers.new("CNC edge bevel","BEVEL"); b.width=bevel; b.segments=3
        ob.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return ob

def beam(name,a,b,radius,material):
    a=Vector(a); b=Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=radius,depth=d.length,location=(a+b)*0.5)
    ob=bpy.context.object; ob.name=name
    ob.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    be=ob.modifiers.new("Rod edge break","BEVEL"); be.width=min(radius*0.25,0.006); be.segments=2
    ob.modifiers.new("Rod normals","WEIGHTED_NORMAL")
    return ob

def hose(name,pts,radius=0.018,material=rubber):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=24
    cu.bevel_depth=radius; cu.bevel_resolution=4
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,pt in zip(sp.bezier_points,pts):
        bp.co=pt; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu); root.objects.link(ob); ob.data.materials.append(material)
    return ob

# Four independent power pods: stepped nacelles, clamping collars, recessed nozzles,
# inner throat, concentric hot alloy rings and stator vanes. Axis is the vehicle Y axis.
engine_centres=[(-0.22,0.55),(-0.22,0.93),(0.22,0.55),(0.22,0.93)]
for idx,(x,z) in enumerate(engine_centres,1):
    # Main long barrel, tapering shoulder and rear nozzle housing.
    cylinder(f"Engine_{idx}_Core_Casing",(x,1.63,z),0.157,0.86,gun,64,0.012)
    cylinder(f"Engine_{idx}_Forward_Shroud",(x,1.17,z),0.172,0.18,dark,64,0.01)
    cylinder(f"Engine_{idx}_Mid_Collar",(x,1.48,z),0.181,0.075,steel,64,0.006)
    cylinder(f"Engine_{idx}_Rear_Collar",(x,1.98,z),0.183,0.085,steel,64,0.006)
    cylinder(f"Engine_{idx}_Nozzle_Bell",(x,2.105,z),0.176,0.19,heat,64,0.01)
    # Deep black throat and stepped concentric rings on the aft-facing opening.
    cylinder(f"Engine_{idx}_Nozzle_Recess",(x,2.205,z),0.139,0.012,inner,64,0.002)
    torus_y(f"Engine_{idx}_Outer_Lip",x,2.214,z,0.151,0.014,steel)
    torus_y(f"Engine_{idx}_Inner_Retainer",x,2.216,z,0.113,0.009,heat)
    cylinder(f"Engine_{idx}_Plasma_Core",(x,2.218,z),0.074,0.006,glow,48,0.001)
    # Six radial stator vanes, set behind the nozzle lip.
    for vane in range(6):
        a=2*math.pi*vane/6
        p1=(x+math.cos(a)*0.075,2.196,z+math.sin(a)*0.075)
        p2=(x+math.cos(a+0.38)*0.132,2.196,z+math.sin(a+0.38)*0.132)
        p3=(x+math.cos(a+0.38)*0.112,2.196,z+math.sin(a+0.38)*0.112)
        me=bpy.data.meshes.new(f"Engine_{idx}_Stator_{vane}_Mesh")
        me.from_pydata([p1,p2,p3],[],[(0,1,2)]); me.materials.append(steel); me.update()
        ob=bpy.data.objects.new(f"Engine_{idx}_Stator_Vane_{vane}",me); root.objects.link(ob)
    # Longitudinal ribs on the outer nacelle, restrained and evenly spaced.
    for rib in range(8):
        a=2*math.pi*rib/8
        rx=x+math.cos(a)*0.163; rz=z+math.sin(a)*0.163
        beam(f"Engine_{idx}_Axial_Rib_{rib}",(rx,1.31,rz),(rx,1.88,rz),0.006,steel)
    # Two narrow clamp bands per engine.
    for yy in (1.34,1.82):
        torus_y(f"Engine_{idx}_Clamp_{yy}",x,yy,z,0.171,0.009,dark)

# Shared structural yoke ties the 2x2 pods into one compact engine cluster.
box("Engine_Cluster_Central_Spine",(0,1.73,0.74),(0.13,0.82,0.12),dark,0.018)
for x in (-0.22,0.22):
    for z in (0.55,0.93):
        beam("Engine_Mount_Strut_A",(x*0.72,1.16,0.74),(x,1.47,z),0.018,steel)
        beam("Engine_Mount_Strut_B",(x,1.88,0.74),(x,2.08,z),0.018,gun)

# Exposed waist: central gearbox, split side housings, actuator pistons and pipework.
box("Waist_Main_Gearbox",(0,0.94,0.76),(0.34,0.43,0.31),gun,0.035)
box("Waist_Upper_Control_Block",(0,0.91,0.96),(0.25,0.32,0.09),dark,0.018)
for side in (-1,1):
    x=side
    box(f"Waist_Side_Manifold_{side}",(side*0.285,0.93,0.76),(0.16,0.52,0.28),dark,0.025,
        rotation=(0,side*math.radians(8),0))
    # Paired hydraulic rams with visible polished rods.
    beam(f"Waist_Actuator_Sleeve_{side}",(side*0.22,0.69,0.62),(side*0.34,1.23,0.83),0.035,gun)
    beam(f"Waist_Actuator_Rod_{side}",(side*0.25,0.72,0.65),(side*0.37,1.26,0.86),0.012,steel)
    # Braided service loops routed around the outer side of the gearbox.
    hose(f"Waist_Hydraulic_Hose_A_{side}",[(side*0.17,0.68,0.91),(side*0.34,0.75,1.02),
        (side*0.40,0.98,0.98),(side*0.36,1.19,0.88),(side*0.19,1.28,0.92)],0.018,rubber)
    hose(f"Waist_Coolant_Line_{side}",[(side*0.20,0.72,0.58),(side*0.38,0.84,0.55),
        (side*0.41,1.08,0.62),(side*0.30,1.29,0.72)],0.014,heat)
    # Machined mounting brackets.
    box(f"Waist_Bracket_{side}",(side*0.36,1.08,0.70),(0.045,0.18,0.22),steel,0.008,
        rotation=(0,side*math.radians(12),0))

# Ribbed flexible ducts feed each engine from the waist, clearly connecting machinery to pods.
for side in (-1,1):
    for z in (0.55,0.93):
        hose(f"Engine_Feed_Duct_{side}_{z}",[(side*0.18,1.10,z),(side*0.31,1.23,z+0.035),
            (side*0.34,1.42,z+0.025),(side*0.27,1.56,z)],0.027,rubber)
        # Ring ribs around the duct at regular intervals.
        for k in range(5):
            yy=1.20+k*0.07
            torus_y(f"Feed_Duct_Rib_{side}_{z}_{k}",side*0.30,yy,z+0.03,0.027,0.004,steel)

# Angular tail spoiler: two swept dark armor fins above the engine cluster.
for side in (-1,1):
    verts=[(side*0.04,1.43,1.08),(side*0.40,1.55,1.13),(side*0.47,2.03,1.10),
           (side*0.29,2.13,1.06),(side*0.06,1.86,1.04)]
    faces=[(0,1,2,3,4)]
    me=bpy.data.meshes.new(f"Tail_Spoiler_{side}_Mesh"); me.from_pydata(verts,[],faces); me.materials.append(dark); me.update()
    ob=bpy.data.objects.new(f"Tail_Spoiler_Armor_{side}",me); root.objects.link(ob)
    sol=ob.modifiers.new("Spoiler plate thickness","SOLIDIFY"); sol.thickness=0.012
    bev=ob.modifiers.new("Spoiler edge highlight","BEVEL"); bev.width=0.008; bev.segments=3
    ob.modifiers.new("Spoiler weighted normals","WEIGHTED_NORMAL")

# Central aft vent block and narrow luminous louvres.
box("Tail_Central_Vent_Housing",(0,2.12,0.77),(0.18,0.12,0.18),dark,0.018)
box("Tail_Central_Vent_Core",(0,2.185,0.77),(0.115,0.012,0.105),ventglow,0.006)
for k in range(4):
    box(f"Tail_Vent_Louvre_{k}",(0,2.194,0.77+(k-1.5)*0.024),(0.14,0.014,0.009),steel,0.003)

# Add a few fasteners at engine clamps; all remain sub-centimetre at vehicle scale.
for idx,(x,z) in enumerate(engine_centres,1):
    for yy in (1.34,1.82):
        for side in (-1,1):
            # small radial fasteners on the visible upper quadrant
            cylinder(f"Engine_{idx}_Clamp_Bolt_{yy}_{side}",(x+side*0.11,yy,z+0.13),0.008,0.012,steel,12,0.001)

# Restore studio render settings and render four inspection angles.
scene.render.engine="CYCLES"; scene.cycles.samples=64; scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
cams=[o for o in scene.objects if o.type=="CAMERA"]
for cam in cams:
    if cam.name=="CAM_FRONT": 
        cam.location=(0,-13,2.0); cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat("-Z","Y").to_euler()
    elif cam.name=="CAM_SIDE":
        cam.location=(13,0,2.2); cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat("-Z","Y").to_euler()
    elif cam.name=="CAM_REAR_3Q":
        cam.location=(11,11,6); cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat("-Z","Y").to_euler()
if not bpy.data.objects.get("CAM_FRONT_3Q"):
    bpy.ops.object.camera_add(location=(9,-11,5)); cam=bpy.context.object; cam.name="CAM_FRONT_3Q"
    cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat("-Z","Y").to_euler()

# Convert hose curves to mesh so their evaluated geometry is included in budget/export counts.
curves=[o for o in scene.objects if o.type=="CURVE" and not o.name.startswith("Dummy_")]
bpy.ops.object.select_all(action="DESELECT")
for ob in curves: ob.select_set(True)
if curves:
    bpy.context.view_layer.objects.active=curves[0]
    bpy.ops.object.convert(target="MESH")
# Normalize the complete evaluated vehicle (including the new spoiler and nozzle lips)
# to the exact 1.0 x 4.5 x 1.1 m envelope; exclude the scale dummy and studio.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
raw=[o.matrix_world @ Vector(corner) for o in vehicle for corner in o.bound_box]
rawlo=[min(v[i] for v in raw) for i in range(3)]; rawhi=[max(v[i] for v in raw) for i in range(3)]
rawdims=[rawhi[i]-rawlo[i] for i in range(3)]
centre=[(rawlo[i]+rawhi[i])*0.5 for i in range(3)]
factor=[(1.0,4.5,1.1)[i]/rawdims[i] for i in range(3)]
from mathutils import Matrix
world_scale=Matrix.Translation(Vector(centre)) @ Matrix.Diagonal((factor[0],factor[1],factor[2],1.0)) @ Matrix.Translation(-Vector(centre))
for ob in vehicle: ob.matrix_world=world_scale @ ob.matrix_world
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
deps=bpy.context.evaluated_depsgraph_get(); vc=tc=0
for ob in vehicle:
    ev=ob.evaluated_get(deps); me=ev.to_mesh()
    vc+=len(me.vertices); tc+=sum(max(0,len(p.vertices)-2) for p in me.polygons)
    ev.to_mesh_clear()
coords=[o.matrix_world @ Vector(c) for o in vehicle for c in o.bound_box]
lo=[min(v[i] for v in coords) for i in range(3)]; hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE4_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE4_EVALUATED_VERTICES",vc)
print("STAGE4_TRIANGLES",tc)
if vc>=100000: raise RuntimeError(f"Vertex budget exceeded: {vc}")
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam; scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_REAR_3Q")
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
