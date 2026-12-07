"""Bake Mixamo FBX clips to JSON: per frame, each bone's armature-space rotation delta from its T-pose rest.
Run: Blender -b --factory-startup --python tools/blender/mixamo_bake.py   (reads design/mixamo/*.fbx, writes design/mixamo/baked/)"""
import bpy, glob, json, os
OUT = 'design/mixamo/baked'; os.makedirs(OUT, exist_ok=True)
for f in sorted(glob.glob('design/mixamo/*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f, automatic_bone_orientation=False, ignore_leaf_bones=True)
    a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    s, e = [int(v) for v in a.animation_data.action.frame_range]
    W = a.matrix_world.to_quaternion(); sc = bpy.context.scene
    names = [b.name for b in a.pose.bones]
    rest = {n: (W @ a.data.bones[n].matrix_local.to_quaternion()) for n in names}
    frames, hips = [], []
    for fr in range(s, e + 1):
        sc.frame_set(fr); d = {}
        for n in names:
            q = (W @ a.pose.bones[n].matrix.to_quaternion()) @ rest[n].inverted(); q.normalize()
            d[n.split(':')[-1]] = [round(v, 5) for v in q]
        frames.append(d); hips.append([round(v, 4) for v in a.matrix_world @ a.pose.bones[names[0]].head])
    restdir = {n.split(':')[-1]: [round(v, 3) for v in (a.matrix_world.to_3x3() @ (a.data.bones[n].tail_local - a.data.bones[n].head_local)).normalized()] for n in names}
    json.dump({'fps': sc.render.fps, 'frames': frames, 'hips': hips, 'restdir': restdir}, open(os.path.join(OUT, os.path.basename(f)[:-4] + '.json'), 'w'))
    print('BAKED', os.path.basename(f), len(frames))
