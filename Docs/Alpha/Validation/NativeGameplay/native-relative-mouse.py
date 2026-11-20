"""Authorized native AppKit relative mouse event, scoped to this Unreal process.

No Unreal input action, control rotation, targeting, actor or damage API is used.
"""
import ctypes as C
import json
from pathlib import Path
import unreal
objc = C.CDLL('/usr/lib/libobjc.A.dylib')
objc.objc_getClass.argtypes=[C.c_char_p]; objc.objc_getClass.restype=C.c_void_p
objc.sel_registerName.argtypes=[C.c_char_p]; objc.sel_registerName.restype=C.c_void_p

def msg(receiver, selector, result=C.c_void_p, types=(), args=()):
    send=C.CFUNCTYPE(result,C.c_void_p,C.c_void_p,*types)(('objc_msgSend',objc))
    return send(receiver,objc.sel_registerName(selector.encode()),*args)

class CGPoint(C.Structure):
    _fields_=[('x',C.c_double),('y',C.c_double)]

cg=C.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
cg.CGEventCreateMouseEvent.argtypes=[C.c_void_p,C.c_uint32,CGPoint,C.c_uint32];cg.CGEventCreateMouseEvent.restype=C.c_void_p
cg.CGEventSetIntegerValueField.argtypes=[C.c_void_p,C.c_uint32,C.c_int64]
cg.CGEventCreate.argtypes=[C.c_void_p];cg.CGEventCreate.restype=C.c_void_p
cg.CGEventGetLocation.argtypes=[C.c_void_p];cg.CGEventGetLocation.restype=CGPoint
cf=C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation');cf.CFRelease.argtypes=[C.c_void_p]

def native_mouse_move(dx,dy):
    app=msg(objc.objc_getClass(b'NSApplication'),'sharedApplication')
    window=msg(app,'keyWindow') or msg(app,'mainWindow')
    assert window, 'Unreal has no active window'
    number=msg(window,'windowNumber',C.c_long)
    current=cg.CGEventCreate(None);point=cg.CGEventGetLocation(current);cf.CFRelease(current)
    event=cg.CGEventCreateMouseEvent(None,5,point,0)
    for field,value in [(4,dx),(5,dy),(91,number),(92,number)]:cg.CGEventSetIntegerValueField(event,field,int(value))
    native=msg(objc.objc_getClass(b'NSEvent'),'eventWithCGEvent:',types=(C.c_void_p,),args=(event,))
    actual=(msg(native,'deltaX',C.c_double),msg(native,'deltaY',C.c_double))
    msg(app,'postEvent:atStart:',None,(C.c_void_p,C.c_bool),(native,False))
    cf.CFRelease(event)
    print('Native AppKit mouse delta:',actual,'window',number)
