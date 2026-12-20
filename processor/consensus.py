"""Refine calibrated inverse depth by checking the other cameras in world space."""
import cv2
import numpy as np


class DepthConsensus:
    def __init__(self, views, grid, unit=4096):
        self.unit = unit
        self.width, self.height = grid
        y, x = np.indices((self.height, self.width), dtype=np.float32)
        pixels = np.stack((2*x+1, 2*y+1, np.ones_like(x)), axis=-1)
        self.pairs = []
        for i, source in enumerate(views):
            origin = np.r_[source['center'], 1.]
            rays = pixels @ np.float32(source['ray']).T
            pairs = []
            for j, other in enumerate(views):
                if i == j:
                    continue
                projection = np.float32(other['projection'])
                pairs.append((j, rays @ projection[:, :3].T, np.float32(projection @ origin)))
            self.pairs.append(pairs)

    def refine(self, layers):
        inv = [(x[:,:,2].astype(np.float32) + 256*x[:,:,1].astype(np.float32))/self.unit for x in layers]
        result = []
        for i, pairs in enumerate(self.pairs):
            z = 1 / np.maximum(inv[i], .001)
            total, weights = z.copy(), np.ones_like(z)
            for j, ray, base in pairs:
                # Transform this ray to the other camera. Sample nearest depth
                # to avoid mixing foreground fingers with background surfaces.
                other_z = ray[:,:,2]*z + base[2]
                denom = 2*np.maximum(other_z, .001)
                u = (ray[:,:,0]*z+base[0])/denom-.5
                v = (ray[:,:,1]*z+base[1])/denom-.5
                sample = cv2.remap(inv[j],u,v,cv2.INTER_NEAREST)
                slope = ray[:,:,2]
                estimate = (1/np.maximum(sample,.001)-base[2])/np.maximum(slope,.1)
                # Ignore occlusions, grazing rays and incompatible surfaces.
                error = (estimate-z)/(.035*z)
                weight = np.maximum(0,1-error*error)**2
                weight[(sample<=0)|(other_z<=0)|(slope<.35)|(inv[i]<=0)] = 0
                total += weight*estimate
                weights += weight
            code = np.rint(self.unit*weights/total).clip(0,65535).astype(np.uint16)
            code[inv[i]<=0] = 0
            layer = layers[i].copy()
            layer[:,:,1] = code>>8
            layer[:,:,2] = code&255
            result.append(layer)
        return result
