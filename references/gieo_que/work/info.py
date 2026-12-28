
import numpy as np
D='../../../scripts/out/skeleton/'
for n in ['gieo_que_ao_den.npz','gieo_que_ao_den_3d.npz','gieo_que_ao_den_g1_v9.npz','gieo_que_ao_den_g1_v9_ket.npz','gieo_que_ao_den_g1_follow.npz','gieo_que_ao_den_g1_follow_polished.npz']:
    z=np.load(D+n,allow_pickle=True)
    print(n,{k:(z[k].shape if hasattr(z[k],'shape') else z[k]) for k in z.files}, 'fps', z['fps'] if 'fps' in z.files else None)
