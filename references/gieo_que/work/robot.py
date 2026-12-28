
from lib import *
import mujoco, choreograph as ch
model=ch.robot_model()
def load(name): return np.load(name if '/' in str(name) else OUT/f'{name}.npz')['qpos']
def run(name):
    q=load(name) if not isinstance(name,np.ndarray) else name; data=mujoco.MjData(model)
    names=[model.body(b).name for b in range(model.nbody)]
    P=np.empty((len(q),model.nbody,3)); M=np.empty((len(q),model.nbody,3,3)); com=np.empty((len(q),3))
    for i,x in enumerate(q):
        data.qpos[:]=x; mujoco.mj_kinematics(model,data); mujoco.mj_comPos(model,data)
        P[i]=data.xpos; M[i]=data.xmat.reshape(-1,3,3); com[i]=data.subtree_com[0]
    return q,P,M,com,{n:k for k,n in enumerate(names)}
