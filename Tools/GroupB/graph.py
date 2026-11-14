"""Small editor-only DSL. Output is ordinary, editable Blueprint bytecode and graphs."""
import json
import pathlib
import unreal

ROOT = pathlib.Path(unreal.Paths.project_dir()).resolve()
OUT = ROOT / 'Saved' / 'GroupB'
BASE = '/Game/GroupB'
ACT = '/Script/Engine.Actor'
CHAR = '/Script/Engine.Character'
PAWN = '/Script/Engine.Pawn'
AI = '/Script/AIModule.AIController'
SYS = '/Script/Engine.KismetSystemLibrary'
GAME = '/Script/Engine.GameplayStatics'
MATH = '/Script/Engine.KismetMathLibrary'
ARRAY = '/Script/Engine.KismetArrayLibrary'
STR = '/Script/Engine.KismetStringLibrary'
NAV = '/Script/NavigationSystem.NavigationSystemV1'
BB = '/Script/AIModule.BlackboardComponent'

def run(action, asset='', **kw):
    req = dict(action=action, asset=asset, **kw)
    result = json.loads(unreal.GroupBEditorLibrary.run(json.dumps(req)))
    with (OUT / 'authoring.jsonl').open('a') as f:
        f.write(json.dumps({'request':req, 'result':result})+'\n')
    if result.get('error') or result.get('errors') or result.get('compile_errors'):
        (OUT/'last-error.json').write_text(json.dumps({'asset':asset,'action':action,**result},indent=2))
        raise RuntimeError(json.dumps({'asset':asset, 'action':action, **{k:v for k,v in result.items() if k!='nodes'}}, indent=2))
    return result

def cls(bp):
    return bp+'.'+bp.rsplit('/',1)[-1]+'_C'

def create(name, parent=ACT):
    asset=BASE+'/'+name
    run('create',asset,parent=parent)
    return asset

def param(name, type='float', subtype='', container=''):
    return dict(name=name,type=type,subtype=subtype,container=container)

def var(bp,name,type='float',default='',subtype='',container=''):
    run('var',bp,**param(name,type,subtype,container),default=str(default),category='Group B')

def signature(bp,name,inputs=(),outputs=(),delegate=False):
    run('delegate' if delegate else 'function',bp,name=name,inputs=list(inputs),**({'outputs':list(outputs)} if outputs else {}))

def defaults(bp,component='',**props):
    run('defaults',bp,component=component,props={k:str(v) for k,v in props.items()})

def component(bp,name,class_path,parent='',**props):
    return run('component',bp,name=name,**{'class':class_path},parent=parent,props={k:str(v) for k,v in props.items()})

class Pin:
    def __init__(self,node,name='ReturnValue'):
        self.node,self.name=node,name
    def out(self,name):return Pin(self.node,name)

class Graph:
    def __init__(self,bp,name='EventGraph'):
        self.bp,self.name=bp,name
        self.nodes=[];self.links=[];self.tail=[];self.counter=0
        self.self=self.node('self')
        if name!='EventGraph':self.tail=[Pin('entry','then')]
    def node(self,kind,**kw):
        self.counter+=1
        ident=f'n{self.counter}'
        self.nodes.append(dict(id=ident,kind=kind,x=kw.pop('x',(self.counter%7)*310),y=kw.pop('y',(self.counter//7)*250),**kw))
        return Pin(ident,'self' if kind=='self' else 'ReturnValue')
    def bind(self,node,values):
        d={}
        for key,value in values.items():
            if isinstance(value,Pin):self.links.append([value.node,value.name,node.node,key])
            else:d[key]=str(value).lower() if isinstance(value,bool) else str(value)
        if d:
            next(n for n in self.nodes if n['id']==node.node).setdefault('defaults',{}).update(d)
        return node
    def exec(self,node,inp='execute',out='then'):
        for p in self.tail:self.links.append([p.node,p.name,node.node,inp])
        self.tail=[node.out(out)]
        return node
    def event(self,name,owner=ACT):
        p=self.node('event',name=name,**{'class':owner});self.tail=[p.out('then')];return p
    def key(self,key):
        p=self.node('key',key=key);self.tail=[p.out('Pressed')];return p
    def inp(self,name):return Pin('entry',name)
    def get(self,name,target=None,owner=''):
        p=self.node('get',name=name,**{'class':owner})
        if target or owner:self.bind(p,{'self':target or self.self})
        return p.out(name)
    def set(self,name,value,target=None,owner=''):
        p=self.node('set',name=name,**{'class':owner});self.bind(p,{name:value,**({'self':target or self.self} if target or owner else {})});return self.exec(p).out('Output_Get')
    def pure(graph,owner,fn,**values):
        if owner==BB and 'KeyName' in values and not isinstance(values['KeyName'],Pin):
            values['KeyName']=graph.pure(SYS,'MakeLiteralName',Value=values['KeyName'])
        return graph.bind(graph.node('call',**{'class':owner,'function':fn}),values)
    def do(graph,owner,fn,**values):return graph.exec(graph.pure(owner,fn,**values))
    def call(self,fn,target=None,owner=None,**values):
        return self.do(owner or cls(self.bp),fn,**({'self':target} if target else {}),**values)
    def cast(self,obj,class_path):
        p=self.bind(self.node('cast',**{'class':class_path}),{'Object':obj});self.exec(p)
        # In English Unreal's generated cast output uses the class display name.
        label=class_path.rsplit('.',1)[-1].removesuffix('_C')
        import re
        label=re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',label).replace('_',' ')
        return p.out('$cast')
    def if_(self,condition,yes,no=None):
        p=self.bind(self.node('branch'),{'Condition':condition});self.exec(p)
        self.tail=[p.out('then')];yes();ends=list(self.tail)
        self.tail=[p.out('else')]
        if no:no()
        self.tail=ends+self.tail
    def each(self,array,body):
        p=self.bind(self.node('macro',name='ForEachLoop'),{'Array':array});self.exec(p,inp='Exec',out='LoopBody')
        body(p.out('Array Element'),p.out('Array Index'))
        self.tail=[p.out('Completed')]
    def ret(self,**values):
        if not values:
            self.tail=[]
            return
        for p in self.tail:self.links.append([p.node,p.name,'result','execute'])
        for k,v in values.items():
            if not isinstance(v,Pin):raise ValueError('Return values must be pins')
            self.links.append([v.node,v.name,'result',k])
        self.tail=[]
    def notify(self,name,**values):return self.exec(self.bind(self.node('delegate',name=name),values))
    def spawn(self,class_path,transform):
        return self.exec(self.bind(self.node('spawn'),{'Class':class_path,'SpawnTransform':transform,'CollisionHandlingOverride':'DontSpawnIfColliding'}))
    def op(self,fn,a,b=None,**kw):return self.pure(MATH,fn,A=a,**({'B':b} if b is not None else {}),**kw)
    def valid(self,p):return self.pure(SYS,'IsValid',Object=p)
    def now(self):return self.pure(GAME,'GetTimeSeconds')
    def loc(self,p=None):return self.pure(ACT,'K2_GetActorLocation',**({'self':p} if p else {}))
    def build(self, clear=True, remove_guids=()):
        # Interface implementation graphs are created by Unreal without our
        # entry/result comments. Resolve their stable GUIDs before editing.
        if self.name != 'EventGraph':
            current = next(g for g in run('inspect', self.bp)['graphs'] if g['name'] == self.name)
            aliases = {}
            for node in current['nodes']:
                if node['node_class'] == 'K2Node_FunctionEntry': aliases['entry'] = node['id']
                if node['node_class'] == 'K2Node_FunctionResult': aliases['result'] = node['id']
            for link in self.links:
                link[0] = aliases.get(link[0], link[0])
                link[2] = aliases.get(link[2], link[2])
        self.node('comment',text=f'Group B — {self.name}. Runtime logic is implemented in this Blueprint graph.',x=-400,y=-240,w=2500,h=130)
        result=run('graph',self.bp,graph=self.name,clear=clear,remove_guids=list(remove_guids),nodes=self.nodes,links=self.links)
        (OUT/(self.bp.rsplit('/',1)[-1]+'-'+self.name+'.json')).write_text(json.dumps(result,indent=2))
        return result
