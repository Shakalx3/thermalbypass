import bpy, os, math
from mathutils import Vector

# STEP 10 — functional propulsion-feed machinery in the open waist.
# Start from the approved stage-9 artifact; add native Blender geometry only.
out=os.path.abspath("output")
blend=os.path.join(out,"scene.blend")
if not os.path.isfile(blend): raise RuntimeError("Stage-9 scene.blend missing")
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
coll=scene.collection

def material(name,color,rough,metal):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metal
    return m
gun=material("Waist | machined dark titanium",(0.045,0.055,0.064),0.38,0.92)
steel=material("Waist | brushed actuator steel",(0.19,0.22,0.24),0.28,0.96)
black=material("Waist | oil-dark recess",(0.003,0.005,0.007),0.58,0.35)
rubber=material("Waist | braided elastomer",(0.008,0.010,0.012),0.78,0.0)
bronze=material("Waist | heat-treated coupler",(0.12,0.075,0.038),0.34,0.88)

def cyl_between(name,a,b,r,mat,verts=20,bevel=0.002):
    a=Vector(a); b=Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,
        end_fill_type="NGON",location=(a+b)*0.5)
    o=bpy.context.object; o.name=name
    o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    if bevel:
        m=o.modifiers.new("Machined edge break","BEVEL"); m.width=bevel; m.segments=2
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def box(name,loc,scale,mat,bevel=0.008):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new("Rounded machined corners","BEVEL"); m.width=bevel; m.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def hose(name,pts,r,mat):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=10
    cu.bevel_depth=r; cu.bevel_resolution=2
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,pt in zip(sp.bezier_points,pts):
        bp.co=pt; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    o=bpy.data.objects.new(name,cu); coll.objects.link(o); o.data.materials.append(mat)
    return o

# Central reduction gearbox: a tapered, bevelled housing with two inspection covers.
box("Waist_Central_Gearbox_Housing",(0,1.10,0.765),(0.31,0.48,0.18),black,0.035)
box("Waist_Gearbox_Upper_Cover",(0,1.10,0.862),(0.245,0.35,0.035),gun,0.018)
for side in (-1,1):
    box("Waist_Gearbox_Side_Cover_"+str(side),(side*0.166,1.10,0.765),(0.025,0.30,0.105),steel,0.008)
    # Recessed inspection slots, set into the cover.
    for j in range(3):
        box("Waist_Gearbox_Slot_"+str(side)+"_"+str(j),
            (side*0.181,0.99+j*0.105,0.765),(0.004,0.052,0.018),black,0.003)

# Four feed couplings, one for each engine pod, aligned as a coherent 2x2 manifold.
for side in (-1,1):
    for level,z in (("upper",0.915),("lower",0.665)):
        x=side*0.245
        cyl_between("Waist_"+level+"_Feed_Coupler_"+str(side),
            (x,1.30,z),(x,1.66,z),0.052,gun,24,0.004)
        cyl_between("Waist_"+level+"_Coupler_Rim_A_"+str(side),
            (x,1.34,z),(x,1.39,z),0.060,steel,24,0.003)
        cyl_between("Waist_"+level+"_Coupler_Rim_B_"+str(side),
            (x,1.58,z),(x,1.63,z),0.060,bronze,24,0.003)
        # Repeated shallow ribs around each connector sleeve.
        for k in range(4):
            y=1.415+k*0.045
            cyl_between("Waist_"+level+"_Coupler_Rib_"+str(side)+"_"+str(k),
                (x,y,z),(x,y+0.012,z),0.055,steel,24,0.002)

# Paired hydraulic rams with polished piston rods and clevis ends.
for side in (-1,1):
    cyl_between("Waist_Hydraulic_Cylinder_"+str(side),
        (side*0.145,0.78,0.675),(side*0.205,1.43,0.805),0.032,gun,20,0.003)
    cyl_between("Waist_Hydraulic_Piston_"+str(side),
        (side*0.205,1.35,0.789),(side*0.245,1.67,0.855),0.014,steel,16,0.002)
    cyl_between("Waist_Hydraulic_Gland_"+str(side),
        (side*0.205,1.35,0.789),(side*0.211,1.39,0.797),0.039,bronze,20,0.002)

# Braided service loops are routed in matched pairs and terminate at the feed manifolds.
for side in (-1,1):
    hose("Waist_Braided_HighPressure_Line_"+str(side),[
        (side*0.16,0.74,0.87),(side*0.23,0.91,0.93),
        (side*0.30,1.08,0.90),(side*0.32,1.27,0.94),
        (side*0.29,1.48,0.96),(side*0.25,1.62,0.92)],0.014,rubber)
    hose("Waist_Coolant_Return_Line_"+str(side),[
        (side*0.19,0.76,0.61),(side*0.27,0.92,0.58),
        (side*0.32,1.12,0.62),(side*0.35,1.31,0.68),
        (side*0.31,1.50,0.70)],0.011,gun)
    # Small clamp collars at service-line anchor points.
    for j,(y,z) in enumerate(((0.91,0.93),(1.27,0.94),(1.48,0.96))):
        cyl_between("Waist_Line_Clamp_"+str(side)+"_"+str(j),
            (side*0.30,y-0.012,z),(side*0.30,y+0.012,z),0.020,steel,12,0.001)

# Two transverse structural bridges make the engine cluster load path legible.
for y,z in ((0.91,0.70),(1.43,0.78)):
    cyl_between("Waist_Transverse_Load_Bridge_"+str(y),
        (-0.30,y,z),(0.30,y,z),0.018,steel,16,0.002)

# Convert the newly added service curves to meshes, retaining separate named parts.
curves=[o for o in scene.objects if o.type=="CURVE" and o.name.startswith("Waist_")]
bpy.ops.object.select_all(action="DESELECT")
for o in curves:o.select_set(True)
if curves:
    bpy.context.view_layer.objects.active=curves[0]
    bpy.ops.object.convert(target="MESH")

# Evaluate actual geometry and enforce exact envelope and vertex budget.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor"
         and not o.name.startswith(("Dummy_","Studio_"))]
deps=bpy.context.evaluated_depsgraph_get(); vc=tc=0; coords=[]
for o in vehicle:
    ev=o.evaluated_get(deps); me=ev.to_mesh(); me.calc_loop_triangles()
    vc+=len(me.vertices); tc+=len(me.loop_triangles)
    coords.extend(o.matrix_world @ v.co for v in me.vertices)
    ev.to_mesh_clear()
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE10_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE10_EVALUATED_VERTICES",vc)
print("STAGE10_TRIANGLES",tc)
if vc>=100000: raise RuntimeError("Vertex budget exceeded: "+str(vc))
if any(abs(dims[i]-(1.0,4.5,1.1)[i])>0.02 for i in range(3)):
    raise RuntimeError("Dimensions changed: "+str(dims))

bpy.ops.wm.save_as_mainfile(filepath=blend)
scene.render.engine="CYCLES"; scene.cycles.samples=48; scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"; scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam; scene.render.filepath=os.path.join(out,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_REAR_3Q") or bpy.data.objects.get("CAM_FRONT_3Q")
scene.render.filepath=os.path.join(out,"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=blend)
