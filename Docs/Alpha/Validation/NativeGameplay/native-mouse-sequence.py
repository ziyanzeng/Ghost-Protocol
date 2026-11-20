import time

def native_mouse_button(down):
    app=msg(objc.objc_getClass(b'NSApplication'),'sharedApplication')
    window=msg(app,'keyWindow') or msg(app,'mainWindow')
    number=msg(window,'windowNumber',C.c_long)
    current=cg.CGEventCreate(None);point=cg.CGEventGetLocation(current);cf.CFRelease(current)
    event=cg.CGEventCreateMouseEvent(None,1 if down else 2,point,0)
    for field,value in [(1,1),(91,number),(92,number)]:cg.CGEventSetIntegerValueField(event,field,value)
    native=msg(objc.objc_getClass(b'NSEvent'),'eventWithCGEvent:',types=(C.c_void_p,),args=(event,))
    msg(app,'postEvent:atStart:',None,(C.c_void_p,C.c_bool),(native,False));cf.CFRelease(event)

class PendingNativeMouse:
    def __init__(self,dx,dy,clicks=3,hold=0):
        self.world=next(w for w in unreal.ObjectIterator(unreal.World) if w.get_name()=='Lvl_AlphaPrototype' and unreal.GameplayStatics.get_player_controller(w,0))
        self.dx=dx;self.dy=dy;self.started=None;self.index=0
        self.actions=[(.12,True),(.12+hold,False)] if hold else [(t,v) for i in range(clicks) for t,v in [(i*.31+.12,True),(i*.31+.18,False)]]
        self.handle=unreal.register_slate_post_tick_callback(self.tick)
    def tick(self,dt):
        if unreal.GameplayStatics.is_game_paused(self.world):return
        if self.started is None:
            self.started=time.monotonic();native_mouse_move(self.dx,self.dy);return
        if self.index<len(self.actions) and time.monotonic()-self.started>=self.actions[self.index][0]:
            native_mouse_button(self.actions[self.index][1]);self.index+=1
        if self.index==len(self.actions):unreal.unregister_slate_post_tick_callback(self.handle)

def queue_native_mouse(dx,dy,clicks=3,hold=0):
    return PendingNativeMouse(dx,dy,clicks,hold)
