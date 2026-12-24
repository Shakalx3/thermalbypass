import bpy, os, sys
from mathutils import Vector, Matrix

# STEP 6 — enlarge the complete four-pod propulsion cluster to match the reference silhouette.
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out_dir=os.path.abspath(args[args.index("--output-dir")+1]) if "--output-dir" in args else os.path.abspath("output")
scene_path=os.path.join(out_dir,"scene.blend")
if not os.path.exists(scene_path): raise RuntimeError("Stage 5 scene.blend missing")
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene=bpy.context.scene

# Include nacelles, nozzle internals, clamps, feed ducts, mounts and the aft vent/spoiler.
prefixes=("Engine_","Feed_Duct","Tail_Central_Vent","Tail_Vent_","Tail_Spoiler_")
cluster=[o for o in scene.objects if o.type in {"MESH","CURVE"} and o.name.startswith(prefixes)]
if not cluster: raise RuntimeError("No engine cluster objects found")

# World-space bounds define a common pivot: preserve the forward face, expand aft,
# and grow the four pods radially while retaining their 2x2 arrangement.
bpy.context.view_layer.update()
corners=[o.matrix_world @ Vector(c) for o in cluster for c in o.bound_box]
lo=[min(v[i] for v in corners) for i in range(3)]
hi=[max(v[i] for v in corners) for i in range(3)]
pivot=Vector(((lo[0]+hi[0])*0.5,lo[1],(lo[2]+hi[2])*0.5))
sx,sy,sz=1.24,1.14,1.24
M=Matrix.Translation(pivot) @ Matrix.Diagonal((sx,sy,sz,1.0)) @ Matrix.Translation(-pivot)
for ob in cluster:
    ob.matrix_world=M @ ob.matrix_world

# Re-evaluate the whole vehicle, excluding the scale dummy and studio floor.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith("Dummy_")]
coords=[o.matrix_world @ Vector(c) for o in vehicle for c in o.bound_box]
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
rawdims=[hi[i]-lo[i] for i in range(3)]
centre=Vector([(lo[i]+hi[i])*0.5 for i in range(3)])
factor=[(1.0,4.5,1.1)[i]/rawdims[i] for i in range(3)]
N=Matrix.Translation(centre) @ Matrix.Diagonal((factor[0],factor[1],factor[2],1.0)) @ Matrix.Translation(-centre)
for ob in vehicle: ob.matrix_world=N @ ob.matrix_world
bpy.context.view_layer.update()

# Count evaluated vertices and triangles after modifiers and triangulation.
deps=bpy.context.evaluated_depsgraph_get(); vc=tc=0
for ob in vehicle:
    ev=ob.evaluated_get(deps); me=ev.to_mesh()
    vc+=len(me.vertices)
    tc+=sum(max(0,len(p.vertices)-2) for p in me.polygons)
    ev.to_mesh_clear()
coords=[o.matrix_world @ Vector(c) for o in vehicle for c in o.bound_box]
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE6_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE6_EVALUATED_VERTICES",vc)
print("STAGE6_TRIANGLES",tc)
print("STAGE6_ENGINE_CLUSTER_OBJECTS",len(cluster))
print("STAGE6_ENGINE_CLUSTER_SCALE",{"X":sx,"Y":sy,"Z":sz})
if vc>=100000: raise RuntimeError(f"Vertex budget exceeded: {vc}")
if any(abs(dims[i]-(1.0,4.5,1.1)[i])>0.015 for i in range(3)):
    raise RuntimeError(f"Stage 6 envelope drifted: {dims}")

# Preview renders for approval; final 256-sample production setup remains a later stage.
scene.render.engine="CYCLES"
scene.cycles.samples=64
scene.cycles.use_denoising=False
scene.render.resolution_x=1280
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam
    scene.render.filepath=os.path.join(out_dir,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_FRONT_3Q") or bpy.data.objects.get("CAM_REAR_3Q")
scene.render.filepath=os.path.join(out_dir,"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=scene_path)
