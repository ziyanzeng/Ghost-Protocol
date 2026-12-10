"""Keep the player camera independent of animated first-person arm bones."""
from shop_common import *
from blueprint_patches import prefix,inspect_graph,save
SC='/Script/Engine.SceneComponent'
var(P,'AlphaCameraStabilized','bool','false')
signature(P,'StabilizeAlphaViewCamera');g=Graph(P,'StabilizeAlphaViewCamera')
def stabilize():
 # KeepWorld preserves the starting eye height, orientation and .3 camera scale.
 # Root attachment still follows player movement/jumping; weapon animation can
 # no longer move the camera through FirstPersonMesh's animated head socket.
 g.do(SC,'K2_AttachToComponent',self=g.get('FirstPersonCamera'),Parent=g.get('CapsuleComponent'),SocketName='None',LocationRule='KeepWorld',RotationRule='KeepWorld',ScaleRule='KeepWorld',bWeldSimulatedBodies=False)
 g.set('AlphaCameraStabilized',True)
g.if_(g.pure(MATH,'Not_PreBool',A=g.get('AlphaCameraStabilized')),stabilize);g.build()
if not any(n.get('function')=='StabilizeAlphaViewCamera' for n in inspect_graph(P,'CaptureAlphaAim')['nodes']):prefix(P,'CaptureAlphaAim',lambda g:g.call('StabilizeAlphaViewCamera'))
save(P);(ROOT/'Saved/Presentation/camera-stability-authoring.json').write_text(json.dumps(run('compile',P),indent=2))
