"""Prepare the pinned Tactical Shooter Hill Town game meshes for Unreal import.

The original GLBs, their WebP texture and their animated rigid parts are
converted to standard glTF skeletal assets. Run with Pillow installed.
"""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import struct


MODELS = (
    ('PumpShotgun', 'pump', 'PumpCycle', (0.0, 0.129, -0.205),
     'bc3e56f0a8b4d8de8b3ca97d4d5c9fd32d99512a0bb78fbf29a26116ef9cd0f1'),
    ('LightMachineGun', 'magazine', 'MagazineCycle', (0.0, 0.131, -0.205),
     'fce5769f280615ac101676d17ff1a857e1198ad104438201f2632ffdb8ba43df'),
)
COMPONENTS = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
SHAPES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
NORMALIZERS = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}


def glb(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'Unexpected source revision for {path.name}')
    magic, version, size, json_length, json_type = struct.unpack_from('<4s4I', raw)
    assert (magic, version, size, json_type) == (b'glTF', 2, len(raw), 0x4e4f534a)
    return json.loads(raw[20:20 + json_length]), raw[28 + json_length:]


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def read_view(source, payload, index):
    view = source['bufferViews'][index]
    start = view.get('byteOffset', 0)
    return payload[start:start + view['byteLength']]


def read_accessor(source, payload, index):
    accessor = source['accessors'][index]
    buffer = read_view(source, payload, accessor['bufferView'])
    codec = struct.Struct('<' + COMPONENTS[accessor['componentType']] * SHAPES[accessor['type']])
    view = source['bufferViews'][accessor['bufferView']]
    stride = view.get('byteStride', codec.size)
    start = accessor.get('byteOffset', 0)
    values = [codec.unpack_from(buffer, start + i * stride) for i in range(accessor['count'])]
    if accessor.get('normalized'):
        factor = NORMALIZERS[accessor['componentType']]
        values = [tuple(max(-1, component / factor) for component in row) for row in values]
    return values


class SkeletalGlb:
    def __init__(self):
        self.data = bytearray()
        self.document = {
            'asset': {'version': '2.0', 'generator': 'Ghost Protocol shop weapon import'},
            'bufferViews': [], 'accessors': [],
        }

    def view(self, data, target=None):
        self.data.extend(b'\0' * (-len(self.data) % 4))
        item = dict(buffer=0, byteLength=len(data), byteOffset=len(self.data))
        if target is not None:
            item['target'] = target
        self.document['bufferViews'].append(item)
        self.data.extend(data)
        return len(self.document['bufferViews']) - 1

    def accessor(self, values, shape, component=5126, target=None, bounds=False):
        codec = struct.Struct('<' + COMPONENTS[component] * SHAPES[shape])
        view = self.view(b''.join(codec.pack(*value) for value in values), target)
        item = dict(bufferView=view, componentType=component, count=len(values), type=shape)
        if bounds:
            columns = tuple(zip(*values))
            item.update(min=[min(column) for column in columns], max=[max(column) for column in columns])
        self.document['accessors'].append(item)
        return len(self.document['accessors']) - 1

    def write(self, path):
        self.document['buffers'] = [{'byteLength': len(self.data)}]
        body = json.dumps(self.document, separators=(',', ':')).encode('utf-8')
        body += b' ' * (-len(body) % 4)
        self.data.extend(b'\0' * (-len(self.data) % 4))
        header = struct.pack('<4s4I', b'glTF', 2, 28 + len(body) + len(self.data), len(body), 0x4e4f534a)
        path.write_bytes(header + body + struct.pack('<2I', len(self.data), 0x004e4942) + self.data)


def prepare(source_path, output, part, cycle, grip, digest):
    source, payload = glb(source_path, digest)
    target = SkeletalGlb()
    doc = target.document
    nodes = source['nodes']
    joint_index = next(i for i, node in enumerate(nodes) if node.get('name') == part)
    joint = nodes[joint_index]
    joint_position = subtract(joint['translation'], grip)
    identity = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)
    inverse_joint = identity[:12] + tuple(-value for value in joint_position) + (1,)
    inverse_bind = target.accessor([identity, inverse_joint], 'MAT4')
    doc.update(scene=0, scenes=[{'nodes': [0, 2]}], nodes=[
        {'name': 'root', 'children': [1]},
        {'name': part, 'translation': joint_position},
        {'name': source_path.stem, 'mesh': 0, 'skin': 0},
    ], skins=[{'joints': [0, 1], 'skeleton': 0, 'inverseBindMatrices': inverse_bind}])

    primitives = []
    moving_nodes = set(joint['children'])
    for index, node in enumerate(nodes):
        if 'mesh' not in node:
            continue
        scale = node['scale'][0]
        assert node.get('rotation') is None and node['scale'] == [scale] * 3
        position = subtract(node['translation'], grip)
        moving = index in moving_nodes
        if moving:
            position = add(position, joint['translation'])

        for primitive in source['meshes'][node['mesh']]['primitives']:
            source_attrs = primitive['attributes']
            src = lambda attr: read_accessor(source, payload, source_attrs[attr])
            positions = [add(position, (x * scale, y * scale, z * scale))
                         for x, y, z in src('POSITION')]
            count = len(positions)
            normals = src('NORMAL')
            uv = src('TEXCOORD_0') if 'TEXCOORD_0' in source_attrs else [(0, 0)] * count
            attributes = {
                'POSITION': target.accessor(positions, 'VEC3', target=34962, bounds=True),
                'NORMAL': target.accessor(normals, 'VEC3', target=34962),
                'TEXCOORD_0': target.accessor(uv, 'VEC2', target=34962),
                'JOINTS_0': target.accessor([(int(moving), 0, 0, 0)] * count, 'VEC4', 5121, 34962),
                'WEIGHTS_0': target.accessor([(1, 0, 0, 0)] * count, 'VEC4', target=34962),
            }
            indices = target.accessor(read_accessor(source, payload, primitive['indices']), 'SCALAR', 5123, 34963)
            primitives.append(dict(attributes=attributes, indices=indices, material=primitive['material']))

    doc['meshes'] = [{'name': source_path.stem, 'primitives': primitives}]
    doc['materials'] = source['materials']
    if source.get('images'):
        from PIL import Image

        images = []
        for image in source['images']:
            png = BytesIO()
            with Image.open(BytesIO(read_view(source, payload, image['bufferView']))) as webp:
                webp.save(png, 'PNG')
            images.append(dict(name=image['name'], mimeType='image/png', bufferView=target.view(png.getvalue())))
        doc.update(images=images, samplers=source['samplers'], textures=[
            dict(sampler=texture['sampler'], source=texture['extensions']['EXT_texture_webp']['source'])
            for texture in source['textures']
        ])

    # The two source clips share a turnaround pose. Join their keys into one
    # cycle and let the Blueprint choose the play rate for each firing or reload.
    times, poses = [], []
    for clip in source['animations']:
        assert clip['channels'][0]['target'] == {'node': joint_index, 'path': 'translation'}
        keys = clip['samplers'][0]
        clip_times = read_accessor(source, payload, keys['input'])
        clip_poses = read_accessor(source, payload, keys['output'])
        offset = times[-1][0] if times else 0
        first = 1 if times else 0
        times.extend((t + offset,) for t, in clip_times[first:])
        poses.extend(subtract(pose, grip) for pose in clip_poses[first:])
    doc['animations'] = [{
        'name': cycle,
        'samplers': [dict(input=target.accessor(times, 'SCALAR', bounds=True),
                          output=target.accessor(poses, 'VEC3'), interpolation='LINEAR')],
        'channels': [{'sampler': 0, 'target': {'node': 1, 'path': 'translation'}}],
    }]
    target.write(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_directory', type=Path)
    args = parser.parse_args()
    for name, part, cycle, grip, digest in MODELS:
        prepare(args.source_directory / f'{name}.glb', args.source_directory / f'SK_{name}.glb',
                part, cycle, grip, digest)
