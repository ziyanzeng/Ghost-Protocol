"""Append weapon/reload/settings feedback to the existing economy HUD."""
def revision_hud():
    signature(CHUD,'DrawCombatRevision',[param('Width','int')])
    g=Graph(CHUD,'DrawCombatRevision')
    def draw(text,y,color='(R=0.9,G=0.95,B=1,A=1)'):
        g.do('/Script/Engine.HUD','DrawText',Text=text,TextColor=color,ScreenX=g.op('Subtract_DoubleDouble',g.inp('Width'),520),ScreenY=y,Scale=1.05)
    draw('R reload | B rifle mode | Esc settings',480)
    pawn=g.pure(GAME,'GetPlayerPawn',PlayerIndex=0)
    def weapon():
        p=g.cast(pawn,cls(CP));w=g.get('Current Weapon',p,cls(SHOOTER))
        def status():
            mode=g.pure(MATH,'SelectString',A='SEMI',B=g.pure(MATH,'SelectString',A='BURST 2',B='AUTO',bPickA=eq(g,g.get('FireMode',w,cls(WEAPON)),1)),bPickA=eq(g,g.get('FireMode',w,cls(WEAPON)),0))
            label=g.pure(MATH,'SelectString',A='RIFLE | ',B='PISTOL | ',bPickA=g.get('SupportsFireModes',w,cls(WEAPON)))
            ammo=g.pure(STR,'BuildString_Int',AppendTo=g.pure(STR,'BuildString_Int',AppendTo='',Prefix='  |  ',InInt=g.get('Current Bullets',w,cls(WEAPON)),Suffix=' / '),Prefix='',InInt=g.get('Mag Size',w,cls(WEAPON)),Suffix='')
            draw(g.pure(STR,'Concat_StrStr',A=g.pure(STR,'Concat_StrStr',A=label,B=mode),B=ammo),510)
            def reloading():
                remaining=g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('ReloadEndsAt',w,cls(WEAPON)),g.now()),B=0)
                tenths=g.pure(MATH,'Divide_DoubleDouble',A=g.pure(MATH,'FCeil',A=mul(g,remaining,10)),B=10)
                percent=mul(g,100,g.op('Subtract_DoubleDouble',1,g.op('Divide_DoubleDouble',remaining,g.pure(MATH,'FMax',A=g.get('ReloadSeconds',w,cls(WEAPON)),B=.01))))
                progress=g.pure(STR,'BuildString_Int',AppendTo=g.pure(STR,'BuildString_Double',AppendTo='',Prefix='RELOADING  ',InDouble=tenths,Suffix=' s  |  '),Prefix='',InInt=g.pure(MATH,'FTrunc',A=percent),Suffix='%')
                draw(progress,540,'(R=1,G=0.8,B=0.1,A=1)')
            g.if_(g.get('Reloading',w,cls(WEAPON)),reloading)
        g.if_(g.valid(w),status)
    g.if_(g.valid(pawn),weapon)
    director=getactor(g,D)
    def failure():
        d=g.cast(director,cls(D));reason=g.get('FailureReason',d,cls(D))
        g.if_(g.op('Greater_IntInt',g.pure(STR,'Len',S=reason),0),lambda:draw(reason,570,'(R=1,G=0.4,B=0.15,A=1)'))
    g.if_(g.valid(director),failure);g.build()
    nodes=event_nodes(CHUD);event=next(n for n in nodes if n['node_class']=='K2Node_Event' and any(p['name']=='SizeX' for p in n['pins']))
    if not any(n.get('function')=='DrawCombatRevision' for n in nodes):
        g=Graph(CHUD);g.tail=[Pin(event['id'],'then')];call=g.call('DrawCombatRevision',Width=Pin(event['id'],'SizeX'))
        for e in event['edges']:
            if e['direction']=='out' and e['pin']=='then':g.links.append([call.node,'then',e['node'],e['other_pin']])
        g.build(clear=False)
    assert unreal.EditorAssetLibrary.save_asset(CHUD,only_if_is_dirty=False)
