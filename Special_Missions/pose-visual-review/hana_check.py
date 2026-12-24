import numpy as np,cv2,struct,json
from pathlib import Path
def load(f):
 global j,ns,bin,par,W,P
 b=f.read_bytes();end=20+struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:end]);ns=j['nodes'];bin=b[end:];par={c:i for i,n in enumerate(ns) for c in n.get('children',[])}
 W={};P={};fk()
def R(v):return cv2.Rodrigues(np.array(v,float))[0]
def rot(q):
 v=np.array(q[:3]);return R(v*2*np.arctan2(np.linalg.norm(v),q[3])/(np.linalg.norm(v)+1e-18))
def fk():
 for i in reversed(range(70)):
  a=par.get(i,-1);n=ns[i];u=W.get(a,np.eye(3));P[i]=P.get(a,np.zeros(3))+u@n.get('translation',[0,0,0]);W[i]=u@rot(n.get('rotation',[0,0,0,1]))
def acc(k):
 a=j['accessors'][k];b=j['bufferViews'][a['bufferView']];return np.frombuffer(bin,{5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],offset=8+b.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]).reshape(a['count'],-1)
def mesh():
 s=j['skins'][0];M=np.array([np.column_stack((W[i],P[i])) for i in s['joints']])@acc(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 for m in j['meshes']:
  p=m['primitives'][0];a=p['attributes'];v=acc(a['POSITION']);t=M[acc(a['JOINTS_0'])];w=acc(a['WEIGHTS_0']);yield np.einsum('ijkl,ij,il->ik',t,w,np.c_[v,np.ones(len(v))]),acc(p['indices']).reshape(-1,3),np.array(s['joints'])[acc(a['JOINTS_0'])[np.arange(len(v)),w.argmax(1)]]
def hit(a,b):
 lo=b.min(1);hi=b.max(1);res=[]
 for chunk in np.array_split(a,len(a)//120+1):
  i,k=np.nonzero(((chunk.min(1)[:,None]<=hi)&(chunk.max(1)[:,None]>=lo)).all(2))
  if not len(i):continue
  p,q,s=b[k].transpose(1,0,2);e=q-p;g=s-p
  for h in range(3):
   v=chunk[i,h];u=chunk[i,(h+1)%3]-v
   dot=lambda x,y:(x*y).sum(1)
   z=np.cross(u,g);det=dot(e,z);t=v-p;m=np.cross(t,e)
   with np.errstate(all='ignore'):
    x=dot(t,z)/det;y=dot(u,m)/det;l=dot(g,m)/det
   ok=(x>=0)&(y>=0)&(x+y<=1)&(l>0)&(l<1)
   if ok.any():res.extend(v[ok]+l[ok,None]*u[ok])
 return res
def check(path):
 load(path)
 assert not j.get('animations') and len(ns)==70 and len(j['skins'])==1
 for i,name in {2:'LeftFoot',7:'RightFoot',30:'LeftHand',57:'RightHand',35:'Head',64:'Hips',31:'LeftForeArm',58:'RightForeArm',61:'Spine2'}.items():
  assert ns[i]['name']=='mixamorig:'+name
 assert all('matrix' not in n and np.allclose(n.get('scale',[1]*3),1,atol=1e-5) for n in ns)
 assert all('byteStride' not in b for b in j['bufferViews'])
 assert ns[65]['name']=='body_Mixamo' and ns[65]['mesh']==0
 print('ankle delta Z mm',round(abs(P[2][2]-P[7][2])*1000,1))
 v,f,d=next(mesh())
 regions={'face':[35],'L':range(10,31),'R':range(37,58),'knees':[3,4,8,9],'LA':[31,32],'RA':[58,59],'body':[61,62,63,64]}
 for a,b in [('face','L'),('face','R'),('L','R'),('L','knees'),('R','knees'),('LA','knees'),('RA','knees'),('body','knees')]:
  def group(n):
   mask=np.isin(d,list(regions[n]));return v[f[mask[f].sum(1)>=2]],v[mask]
  x,u=group(a);y,w=group(b)
  if a=='body':y=y[y.mean(1)[:,2]>.155]
  pts=hit(x,y)+hit(y,x)
  dist=min(np.linalg.norm(g[:,None]-w,axis=2).min() for g in np.array_split(u,6))
  print(a,b,round(dist*1000,1),len(pts),np.mean(pts,0).round(3) if pts else '')
 print('floor',*[round(v[np.isin(d,[k,k+1,k+2]),1].min()*1000,1) for k in [0,5]])
if __name__=='__main__':
 import sys
 check(Path(sys.argv[1]))
