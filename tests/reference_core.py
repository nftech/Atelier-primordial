"""Reference numerical kernels. Arrays are indexed [z,y,x], positions (x,y,z).
The 0.2 JavaScript models are approximations, not exact Flow-Lenia or atomic chemistry.
"""
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product
import numpy as np
from scipy import ndimage as ndi

FIELDS=('a','b','w','gas','water','solid','heat')
MODES=('bays','lenia','flowrt','flow','chem')
DEFAULTS=dict(mu=.23,sigma=.065,dt=.12,mob=.18,theta=1.,feed=.023,kill=.055,storm=0.)

@dataclass
class World:
    fields: dict
    mode: str='flowrt'
    terrain: str='open'
    tick: int=0
    params: dict=field(default_factory=lambda:DEFAULTS.copy())
    @property
    def shape(self): return self.fields['a'].shape
    def clone(self):
        return World({k:v.copy() for k,v in self.fields.items()},self.mode,self.terrain,self.tick,self.params.copy())
    def mass(self):
        return float(sum(self.fields[k].sum() for k in ('a','b','w') if k=='a' or self.mode=='chem'))
    def validate(self):
        if self.mode not in MODES or len(self.shape)!=3 or min(self.shape)<1: raise ValueError('world')
        if set(self.fields)!=set(FIELDS) or any(v.shape!=self.shape or not np.isfinite(v).all() or (v < -1e-10).any() for v in self.fields.values()): raise ValueError('fields')
        if any((self.fields[k]>1).any() for k in ('solid','water')): raise ValueError('fraction')
        if set(self.params)!=set(DEFAULTS) or any(not np.isfinite(v) or v<0 for v in self.params.values()) or min(self.params[k] for k in ('sigma','theta','dt'))<=0: raise ValueError('parameters')
        if not isinstance(self.tick,int) or self.tick<0: raise ValueError('tick')
        if any((self.fields[k][self.fields['solid']>=.99]>1e-10).any() for k in ('a','b','w')): raise ValueError('solid exclusion')


def new_world(n=24,mode='flowrt',terrain='marsh'):
    if not isinstance(n,int) or not 4<=n<=128 or mode not in MODES or terrain not in ('marsh','fault','sea','open'): raise ValueError('configuration')
    z,y,x=np.indices((n,n,n)); f={k:np.zeros((n,n,n),dtype=np.float64) for k in FIELDS}
    # Coordinates scale with the volume; 24 gives the JavaScript fixture exactly.
    X,Y,Z=(v*24/n for v in (x,y,z))
    if terrain=='fault': f['solid'][:]=((X>=11)&(X<=12)&~((Z>=4)&(Z<=7)&(Y>=8)&(Y<=15)))
    if terrain=='marsh': f['solid'][:]=Z<3+np.floor(1.5*np.sin(X*.4)*np.cos(Y*.3))
    f['water'][:]=np.where(Z<12,.85,.25) if terrain=='marsh' else {'fault':.55,'sea':.95,'open':.7}[terrain]
    f['heat'][:]=25+15*np.maximum(0,1-np.maximum(0,np.abs(X-8)-2)/8) if terrain=='marsh' else (25+35*(1-z/(n-1)) if terrain=='fault' else 25)
    f['gas'][:]=np.where(f['solid']>.99,.15,.5)
    if mode=='chem': f['a'][:]=1-f['solid']
    w=World(f,mode,terrain); w.params['storm']=.25 if terrain=='marsh' else 0.
    return w


def seed(w,kind='ring',center=None):
    n=w.shape[0]; cx,cy,cz=center or (n//3,n//2,n//2)
    f=w.fields
    if w.mode=='bays':
        for dz in (0,1):
            for dx,dy in ((1,0),(2,1),(0,2),(1,2),(2,2)):
                x,y,z=cx+dx-1,cy+dy-1,cz+dz
                if 0<=z<w.shape[0] and 0<=y<w.shape[1] and 0<=x<w.shape[2] and f['solid'][z,y,x]<.99: f['a'][z,y,x]=1
        return
    z,y,x=np.indices(w.shape); x=x-cx;y=y-cy;z=z-cz
    if kind=='ring': v=np.exp(-((np.hypot(x,y)-3)**2+z*z)/2)
    elif kind=='pair': v=np.maximum(np.exp(-((x-2)**2+y*y+z*z)/4),np.exp(-((x+2)**2+y*y+z*z)/4))
    elif kind=='ball': v=np.exp(-(x*x+y*y+z*z)/7)
    else: raise ValueError('seed')
    active=(v>=.04)&(np.maximum.reduce([abs(x),abs(y),abs(z)])<=5)&(f['solid']<.99)
    if w.mode=='chem':
        f['b'][active]=np.maximum(f['b'][active],.45*v[active]);f['a'][active]=np.maximum(0,1-f['b'][active]-f['w'][active])
    else:f['a'][active]=np.maximum(f['a'][active],.85*v[active])

@lru_cache(maxsize=8)
def shell(radius=3):
    z,y,x=np.indices((2*radius+1,)*3)-radius;r=np.sqrt(x*x+y*y+z*z)/radius
    k=np.exp(-.5*((r-.55)/.18)**2)*((r<=1)&(r>0));return k/k.sum()


def affinity(a,solid,p):
    u=ndi.convolve(a,shell(),mode='constant',cval=0.)
    return np.where(solid>=.99,0.,2*np.exp(-.5*((u-p['mu'])/p['sigma'])**2)-1)


def pairs(shape):
    for ax in range(3):
        lo=[slice(None)]*3; hi=lo.copy();lo[ax]=slice(None,-1);hi[ax]=slice(1,None)
        yield tuple(lo),tuple(hi)


def transfer(a,solid,potential,rate,wet=None):
    """Simultaneous face flux; each source has a shared outgoing mass budget."""
    if a.min() < -1e-10: raise ValueError("negative mass before transport")
    a=np.maximum(a,0.); outgoing=np.zeros_like(a); edges=[]
    for i,j in pairs(a.shape):
        permeability=(1-solid[i])*(1-solid[j])*(solid[i]<.99)*(solid[j]<.99);
        if wet is not None: permeability=permeability*(.15+.85*(wet[i]+wet[j])/2)
        d=rate*permeability*(potential[i]-potential[j]); f=np.minimum(np.maximum(d,0),a[i]);b=np.minimum(np.maximum(-d,0),a[j]);outgoing[i]+=f;outgoing[j]+=b;edges.append((i,j,f,b))
    scale=np.ones_like(a);np.divide(a,outgoing,out=scale,where=outgoing>0);scale=np.minimum(1,scale)
    delta=np.zeros_like(a)
    for i,j,f,b in edges:
        net=f*scale[i]-b*scale[j];delta[i]-=net;delta[j]+=net
    result=a+delta
    if result.min() < -1e-10: raise ArithmeticError("negative mass after transport")
    return np.maximum(result,0.)


def gradient(a,solid,axis):
    left=a.copy();right=a.copy()
    lo,hi=list(pairs(a.shape))[axis]
    left[hi]=np.where(solid[lo]>=.99,a[hi],a[lo]);right[lo]=np.where(solid[hi]>=.99,a[lo],a[hi]);return (right-left)/2


def reintegrate(a,solid,q,p):
    """Eight overlap weights of a shifted unit cube; blocked shares return to source.
    Diagonal corner crossing is allowed, as in 0.2; use face transport to forbid it.
    """
    alpha=np.clip((a/p['theta'])**2,0,1)
    coord=np.indices(a.shape); dest=coord+np.array([np.clip(p['mob']*((1-alpha)*gradient(q,solid,i)-alpha*gradient(a,solid,i)),-.45,.45) for i in range(3)])
    low=np.floor(dest).astype(np.intp); frac=dest-low
    src=np.arange(a.size).reshape(a.shape); result=np.zeros(a.size)
    for bits in product((0,1),repeat=3):
        d=low+np.array(bits)[:,None,None,None];weight=np.prod(np.where(np.array(bits)[:,None,None,None],frac,1-frac),axis=0)
        valid=np.logical_and.reduce([(d[k]>=0)&(d[k]<a.shape[k]) for k in range(3)])
        safe=tuple(np.clip(d[k],0,a.shape[k]-1) for k in range(3));valid&=solid[safe]<.99
        ids=np.where(valid,np.ravel_multi_index(safe,a.shape),src)
        result+=np.bincount(ids.ravel(),weights=(a*weight).ravel(),minlength=a.size)
    return result.reshape(a.shape)


def step(w):
    """One generation; old states read before updates. Terrain fixed."""
    f=w.fields;p=w.params;a=f['a'];solid=f['solid'];water=f['water']; open_=solid<.99
    if w.mode=='bays':
        k=np.ones((3,3,3),np.int16);k[1,1,1]=0; occupied=a>=.5;n=ndi.convolve(occupied.astype(np.int16),k,mode='constant',cval=0)
        f['a']=(open_&np.where(occupied,(n>=5)&(n<=7),n==6)).astype(float)
    elif w.mode=='lenia':f['a']=np.where(open_,np.clip(a+p['dt']*affinity(a,solid,p),0,1),0.)
    elif w.mode=='flowrt':f['a']=reintegrate(a,solid,affinity(a,solid,p),p)
    elif w.mode=='flow':
        alpha=np.clip((a/p['theta'])**2,0,1);pot=alpha*a-(1-alpha)*affinity(a,solid,p);f['a']=transfer(a,solid,pot,p['mob'],water)
    elif w.mode=='chem':
        a,b,v=[transfer(f[k],solid,f[k],p['mob']*m,water) for k,m in zip(('a','b','w'),(.6,.24,.4))]
        k=.3+.7*np.clip((f['heat']-10)/50,0,1);r=np.minimum(a,p['dt']*k*a*b*b)*open_;d=np.minimum(b,p['dt']*(p['feed']+p['kill'])*b)*open_;s=np.minimum(v,p['dt']*p['feed']*v)*open_
        f['a']=a-r+s;f['b']=b+r-d;f['w']=v+d-s
    else:raise ValueError('mode')
    f['gas']=transfer(f['gas'],solid*.8,f['gas'],.08);w.tick+=1
    if p['storm']>0 and w.tick%30==0 and w.mode not in ('bays','lenia'):
        for k in (('a','b') if w.mode=='chem' else ('a',)):f[k]=transfer(f[k],solid,f[k],p['storm']*.25,water)
    return w
