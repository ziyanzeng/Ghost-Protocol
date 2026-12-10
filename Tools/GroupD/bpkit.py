"""Small helpers for authoring Blueprints from editor Python through Epic's MCP toolsets.

Graphs are written with the Blueprint graph DSL (BlueprintTools.write_graph_dsl), which
replaces a function graph's contents. Components are added with SubobjectDataSubsystem.
Run inside the editor (Tools/GroupB/editor_session.py queue or the Output Log `py` command).
"""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType


def _ct(container):
    return getattr(ContainerType, container) if isinstance(container, str) else container

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SDL = unreal.SubobjectDataBlueprintFunctionLibrary


def bp_class(path):
    return path + '.' + path.rsplit('/', 1)[-1] + '_C'


def ensure_bp(path, parent):
    """Create (or load) a Blueprint asset with the given parent class."""
    if EAL.does_asset_exist(path):
        bp = unreal.load_asset(path)
        if BT.get_parent(bp) != parent:
            BT.set_parent(bp, parent)
        return bp
    folder, name = path.rsplit('/', 1)
    bp = BT.create(folder, name, unreal.Actor.static_class() if parent == unreal.Actor.static_class() else parent)
    if BT.get_parent(bp) != parent:
        BT.set_parent(bp, parent)
    return bp


def ensure_widget(path):
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    folder, name = path.rsplit('/', 1)
    factory = unreal.WidgetBlueprintFactory()
    factory.set_editor_property('parent_class', unreal.UserWidget)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.WidgetBlueprint, factory)


def variables(bp):
    import json
    r = BT.list_variables(bp)
    if isinstance(r, str):
        r = json.loads(r)
    return {str(getattr(v, 'name', v)) for v in r}


def var(bp, name, type_name, default=None, editable=False, container=None, category=None):
    """Add a member variable once; set its default on the CDO after compile."""
    if name not in variables(bp):
        if container:
            BT.add_variable(bp, name, type_name, None, _ct(container))
        else:
            BT.add_variable(bp, name, type_name)
    if category:
        BT.set_variable_category(bp, name, category)
    if editable:
        try:
            BT.set_variable_instance_editable(bp, name, True)
        except Exception:
            pass


def object_var(bp, name, cls, editable=False, container=None, category=None):
    if name not in variables(bp):
        if container:
            BT.add_object_variable(bp, name, cls, None, _ct(container))
        else:
            BT.add_object_variable(bp, name, cls)
    if category:
        BT.set_variable_category(bp, name, category)
    if editable:
        try:
            BT.set_variable_instance_editable(bp, name, True)
        except Exception:
            pass


def function(bp, name, inputs=(), outputs=()):
    """Return a function graph, creating it with its signature if needed.

    inputs/outputs: sequences of (name, type) or (name, type, container).
    Object parameters use a class object as the type.
    """
    graph = BEL.find_graph(bp, name)
    if graph:
        return graph
    graph = BT.add_function_graph(bp, name)
    for is_input, params in ((True, inputs), (False, outputs)):
        for p in params:
            pname, ptype = p[0], p[1]
            container = p[2] if len(p) > 2 else None
            if isinstance(ptype, str):
                if container:
                    BT.add_function_param(graph, pname, ptype, is_input, _ct(container))
                else:
                    BT.add_function_param(graph, pname, ptype, is_input)
            else:
                if container:
                    BT.add_object_function_param(graph, pname, ptype, is_input, _ct(container))
                else:
                    BT.add_object_function_param(graph, pname, ptype, is_input)
    return graph


LOG = None


def _log_path():
    import os
    return os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_log_dir()), 'Ghost_Protocol_Game.log')


def write(graph, code):
    """Write DSL into a graph. The Python binding only logs DSL failures as
    `LogScript: Warning: ...Error`, so scan the log and raise instead."""
    import os, time
    path = _log_path()
    start = os.path.getsize(path)
    BT.write_graph_dsl(graph, code)
    unreal.SystemLibrary.execute_console_command(None, 'flushlog')
    time.sleep(0.15)
    with open(path, 'rb') as f:
        f.seek(start)
        new = f.read().decode('utf-8', 'replace')
    errors = [l for l in new.splitlines() if 'LogScript: Warning:' in l]
    if errors:
        raise RuntimeError('DSL write failed for ' + graph.get_path_name() + ': ' + ' | '.join(errors))


def event_graph(bp):
    return BEL.find_event_graph(bp)


def component(bp, name, cls, parent_name=None, **props):
    """Add (or find) a component on a Blueprint and set template properties."""
    handles = SDS.k2_gather_subobject_data_for_blueprint(bp)
    by_name = {}
    for h in handles:
        data = SDL.get_data(h)
        obj = SDL.get_object(data)
        if obj:
            by_name[str(SDL.get_variable_name(data))] = (h, obj)
    if name in by_name:
        h, obj = by_name[name]
    else:
        parent = by_name[parent_name][0] if parent_name else handles[0]
        h, fail = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
        if str(fail):
            raise RuntimeError(f'add component {name}: {fail}')
        SDS.rename_subobject(h, unreal.Text(name))
        obj = SDL.get_object(SDL.get_data(h))
    for k, v in props.items():
        obj.set_editor_property(k, v)
    return obj


def compile_save(bp):
    BEL.compile_blueprint(bp)
    path = bp.get_path_name().split('.')[0]
    assert EAL.save_asset(path, only_if_is_dirty=False), path


def cdo(bp):
    return unreal.get_default_object(bp.generated_class())


# ---------------------------------------------------------------- UMG (Epic UMGToolSet)
UMG = unreal.get_default_object(unreal.UMGToolSet)


def umg(name, *args):
    return UMG.call_method(name, tuple(args))


def widget_bp(path, parent=None):
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    folder, name = path.rsplit('/', 1)
    return umg('CreateWidgetBlueprint', folder, name, (parent or unreal.UserWidget).static_class())


def widgets(wb):
    """name -> UMGWidgetInfo for every widget in the tree."""
    info = umg('GetWidgets', wb)
    items = info.get_editor_property('widgets') if hasattr(info, 'get_editor_property') else info
    return {str(i.get_editor_property('widget_name')): i for i in items}


def add(wb, cls, name, parent=None, variable=False, **props):
    """Add a widget once (by name); apply widget props; return (widget, slot)."""
    existing = widgets(wb)
    if name in existing:
        info = existing[name]
    else:
        parent_widget = existing[parent].get_editor_property('widget') if parent else None
        info = umg('AddWidget', wb, cls.static_class(), name, parent_widget, -1)
    widget = info.get_editor_property('widget')
    if variable:
        umg('ToggleWidgetAsVariable', wb, widget, True)
    for k, v in props.items():
        widget.set_editor_property(k, v)
    return widget, info.get_editor_property('slot')


def font(size, typeface='Regular', letter_spacing=0):
    f = unreal.SlateFontInfo()
    f.set_editor_property('font_object', unreal.load_asset('/Engine/EngineFonts/Roboto'))
    f.set_editor_property('typeface_font_name', typeface)
    f.set_editor_property('size', size)
    f.set_editor_property('letter_spacing', letter_spacing)
    return f


def color(r, g, b, a=1.0):
    return unreal.SlateColor(specified_color=unreal.LinearColor(r, g, b, a))


def place(slot, anchor=(0, 0), pos=(0, 0), size=(100, 40), align=(0, 0), auto=False, z=0, anchor_max=None):
    """Configure a CanvasPanelSlot. With anchor_max the slot stretches and pos/size are margins."""
    ld = unreal.AnchorData()
    ld.set_editor_property('anchors', unreal.Anchors(minimum=unreal.Vector2D(*anchor), maximum=unreal.Vector2D(*(anchor_max or anchor))))
    ld.set_editor_property('offsets', unreal.Margin(pos[0], pos[1], size[0], size[1]))
    ld.set_editor_property('alignment', unreal.Vector2D(*align))
    slot.set_editor_property('layout_data', ld)
    slot.set_editor_property('auto_size', auto)
    slot.set_editor_property('z_order', z)


def compile_widget(wb):
    ok = umg('CompileWidgetBlueprint', wb)
    path = wb.get_path_name().split('.')[0]
    assert EAL.save_asset(path, only_if_is_dirty=False), path
    return ok


def brush(r, g, b, a=1.0, outline=None, radius=0.0):
    """Flat (optionally rounded/outlined) SlateBrush for panels and buttons."""
    br = unreal.SlateBrush()
    br.set_editor_property('tint_color', color(r, g, b, a))
    if outline or radius:
        br.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
        o = unreal.SlateBrushOutlineSettings()
        o.set_editor_property('corner_radii', unreal.Vector4(radius, radius, radius, radius))
        o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
        if outline:
            o.set_editor_property('color', color(*outline))
            o.set_editor_property('width', 1.0)
        br.set_editor_property('outline_settings', o)
    else:
        br.set_editor_property('draw_as', unreal.SlateBrushDrawType.BOX)
    return br
