"""Print a summary of a .blend: objects, modifiers, materials, shape keys, armature bones and custom properties."""
import bpy

for ob in bpy.data.objects:
    extra = ''
    if ob.type == 'MESH':
        sk = ob.data.shape_keys.key_blocks.keys() if ob.data.shape_keys else []
        extra = f' verts={len(ob.data.vertices)} mats={[m.name for m in ob.data.materials if m]} shapekeys={len(sk)} {sk[:8]}'
    if ob.type == 'ARMATURE':
        extra = f' bones={len(ob.data.bones)}'
    mods = [f'{m.type}:{m.name}' for m in ob.modifiers]
    print(f'OBJ {ob.name!r} type={ob.type} parent={ob.parent.name if ob.parent else None} hide_render={ob.hide_render} mods={mods}{extra}')
for ob in bpy.data.objects:
    if ob.type == 'ARMATURE':
        names = [b.name for b in ob.pose.bones]
        print('ARMATURE', ob.name)
        print('  control-like bones:', [n for n in names if not n.startswith(('DEF', 'ORG', 'MCH', 'VIS'))][:200])
        props = {k: ob.pose.bones[k].keys() for k in names if ob.pose.bones[k].keys()}
        print('  bones with custom props:', {k: list(v) for k, v in list(props.items())[:40]})
for m in bpy.data.materials:
    print('MAT', m.name)
for c in bpy.data.collections:
    print('COLL', c.name, [o.name for o in c.objects][:12])
