import bpy, os, math
from mathutils import Vector

# STEP 9: sculpt the waist fairings as continuous, crowned side shells.
# Base is the approved stage-8 scene; this script adds only new native Blender geometry.
out=os.path.abspath("output")
blend=os.path.join(out,"scene.blend")
if not os.path.isfile(blend): raise RuntimeError("Stage-8 scene is missing")
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
coll=scene.collection

def make_mat(name, color, rough, metal, coat=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metal
    if "Coat Weight" in p.inputs: p.inputs["Coat Weight"].default_value=coat
    return m

armor=make_mat("Waist | sculpted obsidian fairing",(0.009,0.013,0.018),0.25,0.52,0.32)
edge=make_mat("Waist | graphite edge rail",(0.045,0.055,0.066),0.32,0.88,0.12)
dark=make_mat("Waist | recessed carbon channel",(0.002,0.004,0.006),0.58,0.25)

# The shell is a lofted surface with a shallow crown, narrowing behind the cockpit
# before swelling into the shoulder roots of the engine cluster.
stations=[
 # y, top-inner x/z, upper-mid x/z, outer-crest x/z, lower-outer x/z, lower-inner x/z
 (-0.02, (0.17,0.99),(0.25,1.015),(0.37,0.94),(0.39,0.79),(0.23,0.76)),
 ( 0.28, (0.16,0.98),(0.24,1.00 ),(0.35,0.92),(0.37,0.77),(0.22,0.74)),
 ( 0.60, (0.14,0.94),(0.21,0.96 ),(0.31,0.89),(0.34,0.74),(0.20,0.71)),
 ( 0.91, (0.13,0.90),(0.19,0.92 ),(0.28,0.86),(0.31,0.72),(0.19,0.69)),
 ( 1.18, (0.15,0.92),(0.23,0.95 ),(0.34,0.91),(0.37,0.76),(0.21,0.72)),
 ( 1.43, (0.18,0.97),(0.28,1.00 ),(0.41,0.97),(0.44,0.81),(0.24,0.75)),
 ( 1.67, (0.19,1.00),(0.31,1.025),(0.46,0.99),(0.47,0.83),(0.25,0.76)),
]
verts=[]; faces=[]
for side in (1,-1):
    base=len(verts)
    for y, *profile in stations:
        for x,z in profile:
            # Very slight crown across the panel, giving a formed shell rather than a flat sheet.
            verts.append((side*x,y,z + 0.012*math.sin((x-0.13)/0.34*math.pi)))
    for row in range(len(stations)-1):
        for col in range(4):
            a=base+row*5+col
            if side==1: faces.append((a,a+1,a+6,a+5))
            else: faces.append((a,a+5,a+6,a+1))
me=bpy.data.meshes.new("Waist_Continuous_Fairings_Mesh")
me.from_pydata(verts,[],faces); me.materials.append(armor); me.update()
ob=bpy.data.objects.new("Waist_Continuous_Sculpted_Fairings",me); coll.objects.link(ob)
for p in me.polygons:p.use_smooth=True
solid=ob.modifiers.new("12 mm formed shell","SOLIDIFY"); solid.thickness=0.012; solid.offset=0
bev=ob.modifiers.new("Soft machined perimeter","BEVEL"); bev.width=0.004; bev.segments=2
ob.modifiers.new("Fairing weighted normals","WEIGHTED_NORMAL")

# Raised edge beads trace the upper shoulder sweep and the lower cut line on both sides.
def tube(name, pts, radius, material):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=12
    cu.bevel_depth=radius; cu.bevel_resolution=2
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,pt in zip(sp.bezier_points,pts):
        bp.co=pt; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu); coll.objects.link(ob); ob.data.materials.append(material)
    return ob

for side in (-1,1):
    tube("Waist_Fairing_Upper_Ridge_"+str(side),[
      (side*0.25,-0.02,1.025),(side*0.24,0.28,1.01),
      (side*0.21,0.60,0.97),(side*0.19,0.91,0.93),
      (side*0.23,1.18,0.96),(side*0.31,1.43,1.01),
      (side*0.34,1.67,1.035)],0.009,edge)
    tube("Waist_Fairing_Lower_Cutline_"+str(side),[
      (side*0.39,-0.02,0.79),(side*0.37,0.28,0.77),
      (side*0.34,0.60,0.74),(side*0.31,0.91,0.72),
      (side*0.37,1.18,0.77),(side*0.44,1.43,0.82),
      (side*0.47,1.67,0.84)],0.0045,dark)

# Small inset transition panels break up the fairing without random greebles.
for side in (-1,1):
    pts=[
      (side*0.255,0.22,0.935),(side*0.285,0.55,0.875),
      (side*0.255,0.91,0.845),(side*0.305,1.22,0.88),
      (side*0.375,1.49,0.925)]
    tube("Waist_Recessed_Contour_"+str(side),pts,0.0035,dark)

# Convert the new curves to meshes for deterministic export and topology accounting.
curves=[o for o in scene.objects if o.type=="CURVE" and o.name.startswith("Waist_Fairing_") or o.type=="CURVE" and o.name.startswith("Waist_Recessed_")]
bpy.ops.object.select_all(action="DESELECT")
for c in curves:c.select_set(True)
if curves:
    bpy.context.view_layer.objects.active=curves[0]
    bpy.ops.object.convert(target="MESH")

# Evaluate the actual geometry and world-space bounds, excluding dummy and studio.
bpy.context.view_layer.update()
vehicle=[o for o in scene.objects if o.type=="MESH" and o.name!="Studio_Floor" and not o.name.startswith(("Dummy_","Studio_"))]
deps=bpy.context.evaluated_depsgraph_get(); vcount=tcount=0; coords=[]
for o in vehicle:
    ev=o.evaluated_get(deps); mesh=ev.to_mesh(); mesh.calc_loop_triangles()
    vcount+=len(mesh.vertices); tcount+=len(mesh.loop_triangles)
    coords.extend(o.matrix_world @ v.co for v in mesh.vertices)
    ev.to_mesh_clear()
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
print("STAGE9_BOUNDS_M",{"X":dims[0],"Y":dims[1],"Z":dims[2]})
print("STAGE9_EVALUATED_VERTICES",vcount)
print("STAGE9_TRIANGLES",tcount)
if vcount>=100000: raise RuntimeError("Vertex budget exceeded: "+str(vcount))
if any(abs(dims[i]-(1.0,4.5,1.1)[i])>0.02 for i in range(3)):
    raise RuntimeError("Dimensions changed unexpectedly: "+str(dims))

# Save the new stage separately; preserve the original stage-8 artifact.
bpy.ops.wm.save_as_mainfile(filepath=blend)
scene.render.engine="CYCLES"; scene.cycles.samples=48; scene.cycles.use_denoising=False
scene.render.resolution_x=1280; scene.render.resolution_y=720; scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-0.7
for cam in [o for o in scene.objects if o.type=="CAMERA"]:
    scene.camera=cam
    scene.render.filepath=os.path.join(out,cam.name.lower()+".png")
    bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects.get("CAM_REAR_3Q") or bpy.data.objects.get("CAM_FRONT_3Q")
scene.render.filepath=os.path.join(out,"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=blend)
