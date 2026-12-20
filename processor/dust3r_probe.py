import sys,json,time,gc,argparse
from pathlib import Path
import torch,numpy as np
from safetensors import safe_open
sys.path.insert(0,str(Path('tmp/dust3r').resolve()))
from dust3r.model import AsymmetricCroCo3DStereo
from dust3r.inference import inference
from dust3r.utils.image import load_images
from dust3r.image_pairs import make_pairs
from dust3r.cloud_opt import global_aligner,GlobalAlignerMode
parser=argparse.ArgumentParser();parser.add_argument('--images',nargs='+',required=True);parser.add_argument('--output',required=True);parser.add_argument('--iterations',type=int,default=400);args=parser.parse_args()
torch.set_num_threads(4);torch.manual_seed(17)
print('GPU',torch.cuda.get_device_name(),flush=True)
config=json.loads(Path('tmp/dust3r-weights/config.json').read_text())
with torch.device('meta'):model=AsymmetricCroCo3DStereo(**config)
model.to_empty(device='cuda')
with safe_open('tmp/dust3r-weights/model.safetensors',framework='pt',device='cpu') as weights:
 for name,param in model.named_parameters():
  with torch.no_grad():param.copy_(weights.get_tensor(name))
model.eval();print('Model loaded',flush=True)
images=load_images(args.images,size=512)
pairs=make_pairs(images,scene_graph='complete',prefilter=None,symmetrize=True)
start=time.time();output=inference(pairs,model,'cuda',batch_size=1)
del model;gc.collect();torch.cuda.empty_cache()
scene=global_aligner(output,device='cuda',mode=GlobalAlignerMode.PointCloudOptimizer)
loss=scene.compute_global_alignment(init='mst',niter=args.iterations,schedule='cosine',lr=.01)
np.savez_compressed(args.output,points=np.stack([p.detach().cpu().numpy() for p in scene.get_pts3d()]),images=np.stack(scene.imgs),confidence=np.stack([c.detach().cpu().numpy() for c in scene.im_conf]),poses=scene.get_im_poses().detach().cpu().numpy(),intrinsics=scene.get_intrinsics().detach().cpu().numpy())
print('DONE',time.time()-start,'loss',loss,'peakGB',torch.cuda.max_memory_allocated()/1e9,flush=True)
