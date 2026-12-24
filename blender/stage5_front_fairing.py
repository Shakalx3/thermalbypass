import bpy, math, os, sys
from mathutils import Vector, Matrix

# STEP 5 — front fairing and canopy integration.
# Continue from the complete stage-4 scene; all new geometry is authored to fit its envelope.
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out_dir=os.path.abspath(args[args.index("--output-dir")+1]) if "--output-dir" in args else os.path.abspath("output")
scene_path=os.path.join(out_dir,"scene.blend")
if not os.path.exists(scene_path): raise RuntimeError("Stage 4 scene.blend missing")
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene=bpy.context.scene
root=scene.collection
base_names=set(bpy.data.objects.keys())

def material(name,color,rough,metallic=0.0,coat=0.0,emission=None,strength=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metallic
    if "Coat Weight" in p.inputs: p.inputs["Coat Weight"].default_value=coat
    if emission and "Emission Color" in p.inputs:
        p.inputs["Emission Color"].default_value=(*emission,1)
        p.inputs["Emission Strength"].default_value=strength
    return m

armor=material("Armor | obsidian gloss",(0.006,0.008,0.011),0.22,0.32,0.38)
satin=material("Armor | satin secondary",(0.018,0.022,0.028),0.42,0.38,0.12)
edge=material("Machinery | machined edges",(0.13,0.16,0.19),0.27,0.92)
shadow=material("Front fairing | recessed carbon",(0.0025,0.004,0.006),0.52,0.35)
glass=material("Canopy | smoked blue graphite",(0.008,0.025,0.036),0.16,0.48,0.55)
glint=material("Canopy | cool edge trim",(0.035,0.09,0.12),0.24,0.75)

def surface(name,stations,mat,mirror=True,thickness=0.012,bevel=0.006):
    # station = (y, inner_x, outer_x, inner_z, outer_z, camber)
    verts=[]
    for y,xi,xo,zi,zo,camber in stations:
        verts.extend([(xi,y,zi),(xi+(xo-xi)*0.34,y,zi+camber),
                      (xi+(xo-xi)*0.72,y,zo+camber*0.55),(xo,y,zo)])
    faces=[]
    for j in range(len(stations)-1):
        a=j*4; b=(j+1)*4
        for k in range(3): faces.append((a+k,a+k+1,b+k+1,b+k))
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); root.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    if mirror:
        mm=ob.modifiers.new("Mirror | bilateral fairing","MIRROR"); mm.use_clip=True
    if thickness:
        so=ob.modifiers.new("Stamped plate gauge","SOLIDIFY"); so.thickness=thickness; so.offset=0
    if bevel:
        be=ob.modifiers.new("Edge catch bevel","BEVEL"); be.width=bevel; be.segments=3
        ob.modifiers.new("Weighted surface normals","WEIGHTED_NORMAL")
    return ob

def tube(name,pts,radius,mat):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=20
    cu.bevel_depth=radius; cu.bevel_resolution=4
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,co in zip(sp.bezier_points,pts):
        bp.co=co; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu); root.objects.link(ob); ob.data.materials.append(mat)
    return ob

def blade(name,verts,mat,thick=0.009):
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],[(0,1,2),(0,2,3)]); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); root.objects.link(ob)
    so=ob.modifiers.new("Forged splitter thickness","SOLIDIFY"); so.thickness=thick
    be=ob.modifiers.new("Splitter edge bevel","BEVEL"); be.width=0.004; be.segments=3
    ob.modifiers.new("Splitter normals","WEIGHTED_NORMAL")
    return ob

# Layered dorsal shoulders: raised, tapered plates break up the large uninterrupted front shell.
surface("Front_Dorsal_Outer_Carapace",[
 (-2.12,0.018,0.115,0.655,0.705,0.012),
 (-1.92,0.045,0.205,0.685,0.815,0.028),
 (-1.62,0.075,0.285,0.745,0.935,0.035),
 (-1.25,0.105,0.355,0.815,1.055,0.042),
 (-0.82,0.13,0.425,0.895,1.16,0.045),
 (-0.38,0.145,0.455,0.985,1.245,0.035),
 (0.02,0.14,0.44,1.015,1.275,0.025),
 (0.34,0.12,0.39,1.02,1.24,0.018)],armor)
# Narrow central dorsal blade, tapering into the nose point.
surface("Front_Central_Spine",[
 (-2.20,0.006,0.045,0.615,0.638,0.004),
 (-1.92,0.008,0.075,0.655,0.705,0.012),
 (-1.58,0.012,0.095,0.715,0.795,0.016),
 (-1.18,0.016,0.115,0.785,0.895,0.018),
 (-0.72,0.02,0.13,0.865,1.005,0.016),
 (-0.28,0.02,0.125,0.935,1.075,0.012),
 (0.12,0.018,0.10,0.975,1.105,0.008)],satin,True,0.010,0.005)
# Side cheek armor with a sharp lower break and visible overlapping seam.
surface("Front_Cheek_Armor",[
 (-2.17,0.035,0.105,0.585,0.635,0.008),
 (-1.94,0.08,0.205,0.555,0.665,0.012),
 (-1.63,0.12,0.295,0.545,0.705,0.014),
 (-1.28,0.16,0.365,0.575,0.755,0.018),
 (-0.92,0.20,0.405,0.625,0.795,0.016),
 (-0.55,0.23,0.415,0.685,0.835,0.012)],satin)
# Dark inset channels below each shoulder plate; narrow rails catch the studio strips.
surface("Front_Shoulder_Recess",[
 (-1.82,0.125,0.18,0.705,0.735,0.002),
 (-1.48,0.19,0.245,0.735,0.775,0.002),
 (-1.08,0.245,0.31,0.785,0.825,0.002),
 (-0.68,0.29,0.36,0.835,0.875,0.002),
 (-0.28,0.31,0.375,0.875,0.915,0.002)],shadow,True,0.004,0.002)
for side in (-1,1):
    tube("Front_Shoulder_Trim_"+str(side),[
      (side*0.17,-1.80,0.755),(side*0.245,-1.43,0.815),
      (side*0.315,-1.02,0.875),(side*0.365,-0.58,0.925),
      (side*0.375,-0.20,0.955)],0.0045,edge)

# Three swept gill-like cooling slots per cheek: recessed dark beds with raised metal lips.
for side in (-1,1):
    for i in range(3):
        y0=-1.38+i*0.20
        x0=side*(0.285+i*0.025)
        z0=0.692+i*0.026
        verts=[(x0,y0,z0),(side*(abs(x0)+0.055),y0+0.12,z0+0.018),
               (side*(abs(x0)+0.062),y0+0.16,z0+0.038),(x0,y0+0.035,z0+0.026)]
        blade(f"Cheek_Cooling_Gill_{side}_{i}",verts,shadow,0.004)
        tube(f"Cheek_Gill_Lip_{side}_{i}",[
          (x0,y0,z0+0.004),(side*(abs(x0)+0.035),y0+0.06,z0+0.025),
          (side*(abs(x0)+0.055),y0+0.13,z0+0.041)],0.003,edge)

# Two lower splitter fins, swept rearward and down; all edges stay within the 1 m envelope.
for side in (-1,1):
    blade("Ventral_Splitter_"+str(side),[
      (side*0.025,-2.20,0.595),(side*0.15,-1.90,0.585),
      (side*0.285,-1.45,0.625),(side*0.20,-1.80,0.535)],satin,0.012)
    blade("Outer_Splitter_Tooth_"+str(side),[
      (side*0.16,-1.86,0.575),(side*0.27,-1.62,0.595),
      (side*0.34,-1.25,0.64),(side*0.22,-1.56,0.555)],armor,0.008)

# Recessed narrow maintenance seams and paired fastener seats on upper shoulders.
for side in (-1,1):
    tube("Shoulder_Panel_Seam_"+str(side),[
      (side*0.20,-1.46,0.895),(side*0.30,-1.10,1.005),
      (side*0.365,-0.70,1.105),(side*0.39,-0.28,1.17),
      (side*0.37,0.08,1.18)],0.003,shadow)
    for j,(x,y,z) in enumerate(((0.30,-0.92,1.00),(0.37,-0.35,1.13))):
        # Small hexagonal recessed fastener wells, modeled as beveled faceted plates.
        blade(f"Shoulder_Fastener_Seat_{side}_{j}",[
          (side*x-0.012,y,z),(side*x+0.012,y,z),
          (side*x+0.012,y+0.025,z+0.002),(side*x-0.012,y+0.025,z+0.002)],shadow,0.002)

# Reinforce canopy's rounded helmet-like front rim and hinge transition.
for side in (-1,1):
    tube("Canopy_Outer_Rim_Reinforcement_"+str(side),[
      (side*0.025,-1.72,0.91),(side*0.15,-1.38,1.025),
      (side*0.245,-0.84,1.225),(side*0.265,-0.24,1.345),
      (side*0.215,0.34,1.355),(side*0.12,0.73,1.285)],0.009,edge)
    tube("Canopy_Seal_Gasket_"+str(side),[
      (side*0.035,-1.70,0.895),(side*0.155,-1.34,1.008),
      (side*0.24,-0.82,1.205),(side*0.255,-0.22,1.325),
      (side*0.205,0.36,1.335),(side*0.11,0.72,1.265)],0.005,shadow)

# A slim central brow and a pair of angular cheek transitions visually tie visor to armor.
tube("Canopy_Brow_Spine",[(0,-1.72,0.918),(0,-1.32,1.045),(0,-0.78,1.235),
                           (0,-0.18,1.355),(0,0.34,1.36)],0.006,glint)
for side in (-1,1):
    blade("Visor_Cheek_Transition_"+str(side),[
      (side*0.22,-1.05,1.015),(side*0.31,-0.68,1.075),
      (side*0.28,-0.28,1.16),(side*0.205,-0.60,1.205)],armor,0.006)

# Front-facing intake-like reliefs under the nose, not weapons or landing gear.
for side in (-1,1):
    blade("Nose_Underside_Keel_Fin_"+str(side),[
      (side*0.018,-2.12,0.595),(side*0.095,-1.94,0.575),
      (side*0.16,-1.64,0.59),(side*0.045,-1.88,0.535)],shadow,0.006)

# The previous stages applied one global normalization transform to the entire vehicle.
# Reuse that exact transform for this stage's authored reference-space coordinates.
hinge=bpy.data.objects.get("Canopy_Rear_Hinge_Bar")
if hinge is None: raise RuntimeError("Reference hinge missing; stage 4 scene is incomplete")
ref_scale=hinge.matrix_world.to_scale()
ref_current=hinge.matrix_world.translation.copy()
ref_original=Vector((0.0,0.86,1.19))
stage_transform=Matrix.Translation(ref_current) @ Matrix.Diagonal((ref_scale.x,ref_scale.y,ref_scale.z,1.0)) @ Matrix.Translation(-ref_original)
for ob in [o for o in scene.objects if o.name not in base_names]:
    ob.matrix_world=stage_transform @ ob.matrix_world

# Convert all added curves to meshes before final counts.
curves=[o for o in scene.objects if o.type=="CURVE" and o.name not in base_names]
bpy.ops.object.select_all(action="DESELECT")
for ob in curves: ob.select_set(True)
if curves:
    bpy.context.view_layer.objects.active=curves[0]
    bpy.ops.object.convert(target="MESH")

# Evaluate exact vehicle envelope and topology budget.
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
print("STAGE5_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE5_EVALUATED_VERTICES",vc)
print("STAGE5_TRIANGLES",tc)
if vc>=100000: raise RuntimeError(f"Vertex budget exceeded: {vc}")
if abs(dims[0]-1.0)>0.015 or abs(dims[1]-4.5)>0.015 or abs(dims[2]-1.1)>0.015:
    raise RuntimeError(f"Stage 5 envelope drifted: {dims}")

# Persist verified geometry before rendering; runner Blender lacks OpenImageDenoiser.
bpy.ops.wm.save_as_mainfile(filepath=scene_path)

# Four matching views, 1280x720 previews for approval.
scene.render.engine="CYCLES"; scene.cycles.samples=64; scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam
    scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_FRONT_3Q")
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
