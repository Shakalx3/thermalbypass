import bpy, os
from mathutils import Vector

# Export the approved stage-8 vehicle as a binary STL in metres.
out_dir=os.path.abspath("output")
blend_path=os.path.join(out_dir,"scene.blend")
stl_path=os.path.join(out_dir,"hover_vehicle_stage8.stl")
if not os.path.isfile(blend_path): raise RuntimeError("Missing stage-8 scene.blend")
bpy.ops.wm.open_mainfile(filepath=blend_path)
scene=bpy.context.scene

# Convert any remaining vehicle curves to meshes; omit studio, cameras, lights and pilot dummy.
curves=[o for o in scene.objects if o.type=="CURVE" and not o.name.startswith(("Dummy_","Studio_"))]
bpy.ops.object.select_all(action="DESELECT")
for o in curves:o.select_set(True)
if curves:
    bpy.context.view_layer.objects.active=curves[0]
    bpy.ops.object.convert(target="MESH")

vehicle=[o for o in scene.objects if o.type=="MESH"
         and o.name!="Studio_Floor"
         and not o.name.startswith(("Dummy_","Studio_"))]
if not vehicle: raise RuntimeError("No vehicle mesh objects found for STL export")

# Calculate world-space bounds and evaluated mesh statistics before export.
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
verts=tris=0
allcoords=[]
for ob in vehicle:
    ev=ob.evaluated_get(deps)
    me=ev.to_mesh()
    verts+=len(me.vertices)
    tris+=sum(max(0,len(p.vertices)-2) for p in me.polygons)
    allcoords.extend(ob.matrix_world @ v.co for v in me.vertices)
    ev.to_mesh_clear()
lo=[min(v[i] for v in allcoords) for i in range(3)]
hi=[max(v[i] for v in allcoords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STL_EXPORT_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STL_EXPORT_EVALUATED_VERTICES",verts)
print("STL_EXPORT_TRIANGLES",tris)
print("STL_EXPORT_OBJECTS",len(vehicle))
if verts>=100000: raise RuntimeError("Vertex budget exceeded")
if any(abs(dims[i]-(1.0,4.5,1.1)[i])>0.02 for i in range(3)):
    raise RuntimeError("Unexpected export bounds: "+str(dims))

bpy.ops.object.select_all(action="DESELECT")
for ob in vehicle:ob.select_set(True)
bpy.context.view_layer.objects.active=vehicle[0]
# Blender STL exporter writes a single watertight-or-multi-shell triangle mesh file.
bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True,
                      apply_modifiers=True, ascii_format=False, global_scale=1.0)
if not os.path.isfile(stl_path) or os.path.getsize(stl_path)<1024:
    raise RuntimeError("STL export failed or produced an empty file")
print("STL_EXPORT_FILE",stl_path,os.path.getsize(stl_path))
