"""Idempotent postcondition patch for Group C weapon delivery.

Loaded by economy_graphs.py with the shared Blueprint authoring helpers.
"""
def harden_wallet():
    """Insert postcondition into Group C's existing graph, retaining all guards."""
    inspected=run('inspect',WALLET)
    fn=next(x for x in inspected['graphs'] if x['name']=='GiveWeaponToPlayer')
    if any(n.get('comment')=='Economy grant postcondition' for n in fn['nodes']):return
    grant=next(n for n in fn['nodes'] if n.get('function')=='Add Weapon Class')
    ret=next(n for n in fn['nodes'] if any(p['name']=='Success' and p['default']=='true' for p in n['pins']))
    loaded=next(n for n in fn['nodes'] if n.get('function')=='LoadClassAsset_Blocking')
    g=Graph(WALLET,'GiveWeaponToPlayer');g.tail=[Pin(grant['id'],'then')]
    player=g.cast(g.pure('/Script/Engine.PlayerState','GetPawn'),cls(SHOOTER))
    weapon=g.get('Current Weapon',player,cls(SHOOTER))
    # Also require the actual actor to appear in the holder's inventory.
    def finish(ok):
        for p in g.tail:g.links.append([p.node,p.name,ret['id'],'execute'])
        g.links.append([ok.node,ok.name,ret['id'],'Success']);g.tail=[]
    valid=g.valid(weapon)
    # GetObjectClass is safe for null. The validity and inventory checks prevent
    # a failed spawn/interface call from being recorded as a successful purchase.
    same=g.pure(MATH,'EqualEqual_ClassClass',A=g.pure(GAME,'GetObjectClass',Object=weapon),B=Pin(loaded['id'],'ReturnValue'))
    present=g.pure(ARRAY,'Array_Contains',TargetArray=g.get('Owned Weapons',player,cls(SHOOTER)),ItemToFind=weapon)
    finish(and_(g,valid,and_(g,same,present)))
    g.node('comment',text='Economy grant postcondition',x=-400,y=-450,w=1800,h=100)
    g.build(clear=False)
