from pathlib import Path
import sys,time,json,argparse
parser=argparse.ArgumentParser(description="Experimental VGGT camera/depth probe; outputs predictions, not a verified reconstruction.")
parser.add_argument("--images",nargs=3,required=True)
parser.add_argument("--output",required=True)
parser.add_argument("--mode",choices=["pad","crop"],default="pad")
args=parser.parse_args()
import torch,numpy as np
from safetensors import safe_open
sys.path.insert(0,str(Path('tmp/vggt').resolve()))
from vggt.models.vggt import VGGT
from vggt.utils.load_fn import load_and_preprocess_images
from vggt.utils.pose_enc import pose_encoding_to_extri_intri
from vggt.utils.geometry import unproject_depth_map_to_point_map
print('GPU',torch.cuda.get_device_name(),flush=True)
torch.set_num_threads(4)
with torch.device('meta'):
 model=VGGT(enable_point=False,enable_track=False)
model.to_empty(device='cuda');model.to(dtype=torch.bfloat16)
model.camera_head.float();model.depth_head.float()
with safe_open('tmp/vggt-weights/model.safetensors',framework='pt',device='cpu') as weights:
 for name,param in model.named_parameters():
  with torch.no_grad():param.copy_(weights.get_tensor(name))
model.aggregator._resnet_mean=torch.tensor([.485,.456,.406],device='cuda',dtype=torch.bfloat16).view(1,1,3,1,1)
model.aggregator._resnet_std=torch.tensor([.229,.224,.225],device='cuda',dtype=torch.bfloat16).view(1,1,3,1,1)
model.eval()
images=load_and_preprocess_images(args.images,mode=args.mode).cuda()[None]
print('Loaded',images.shape,torch.cuda.memory_allocated()/1e9,flush=True)
t=time.time()
with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16):
 tokens,idx=model.aggregator(images)
with torch.inference_mode():
 tokens=[t.float() if t is not None else None for t in tokens]
 pose=model.camera_head(tokens)[-1]
 depth,confidence=model.depth_head(tokens,images,idx,frames_chunk_size=1)
 extrinsic,intrinsic=pose_encoding_to_extri_intri(pose.float(),images.shape[-2:])
depth=depth.float().cpu().numpy()[0];confidence=confidence.float().cpu().numpy()[0]
e=extrinsic.float().cpu().numpy()[0];k=intrinsic.float().cpu().numpy()[0]
points=unproject_depth_map_to_point_map(depth,e,k)
np.savez_compressed(args.output,depth=depth,confidence=confidence,extrinsic=e,intrinsic=k,points=points,images=images.float().cpu().numpy()[0])
print('DONE',time.time()-t,'peak GB',torch.cuda.max_memory_allocated()/1e9, 'depth',np.percentile(depth,[1,50,99]),flush=True)
