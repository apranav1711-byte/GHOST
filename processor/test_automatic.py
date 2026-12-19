"""Failure gates and timing contracts for automatic uploads."""
import unittest
from unittest.mock import patch
from automatic import align_triplet, AmbiguousAudio
import numpy as np
import cv2
import tempfile
from pathlib import Path
from automatic import sound_offset, fixed_camera, sample_video
from pipeline import frames


class AutomaticTests(unittest.TestCase):
    def test_bridge_and_timing_checks(self):
        for pairs in [[(.5,.8), AmbiguousAudio(), (-.3,.6)],
                      [AmbiguousAudio(), (.2,.7), (-.3,.6)]]:
            with patch('automatic.sound_offset',side_effect=pairs):
                np.testing.assert_allclose(align_triplet(range(3))[0],[0,.5,.2])
        for pairs in [[(.5,.8),(.2,.7),(-.1,.8)],
                      [AmbiguousAudio(),AmbiguousAudio(),(.2,.9)],
                      [(.5,.8),ValueError("drift"),(-.3,.6)]]:
            with patch('automatic.sound_offset',side_effect=pairs), self.assertRaises(ValueError):
                align_triplet(range(3))

    def setUp(self):
        self.rate = 8000
        rng = np.random.default_rng(14)
        self.sound = rng.normal(0,.08,self.rate*12).astype(np.float32)

    def test_delayed_recording_offset_sign_and_gain(self):
        other = np.r_[np.zeros(6000),self.sound*.35].astype(np.float32)
        offset,confidence = sound_offset(self.sound,other,self.rate)
        self.assertAlmostEqual(offset,.75,places=3)
        self.assertGreater(confidence,.9)
        inverse,_ = sound_offset(other,self.sound,self.rate)
        self.assertAlmostEqual(inverse,-.75,places=3)

    def test_unrelated_and_silent_audio_do_not_make_a_clock(self):
        rng = np.random.default_rng(11)
        for other in [np.zeros_like(self.sound),rng.normal(0,.08,len(self.sound))]:
            with self.assertRaises(ValueError):
                sound_offset(self.sound,other,self.rate)

    def test_repeating_tone_is_ambiguous(self):
        tone = np.sin(np.arange(len(self.sound))*2*np.pi*440/self.rate).astype(np.float32)
        with self.assertRaises(ValueError):
            sound_offset(tone,tone,self.rate)

    def test_camera_motion_is_rejected(self):
        rng = np.random.default_rng(22)
        image = rng.integers(0,256,(360,640,3),dtype=np.uint8)
        image = cv2.GaussianBlur(image,(3,3),.5)
        fixed_camera(image,image.copy())
        moved = cv2.warpAffine(image,np.float32([[1,0,25],[0,1,0]]),(640,360))
        with self.assertRaisesRegex(ValueError,"camera moved"):
            fixed_camera(image,moved)

    def test_automatic_preserves_portrait_and_legacy_capture_restriction(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'portrait.mp4'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),10,(96,160))
            self.assertTrue(writer.isOpened())
            for _ in range(20):writer.write(np.full((160,96,3),128,np.uint8))
            writer.release()
            images=sample_video(path,[0,.5,1.])
            self.assertEqual(len(images),3)
            self.assertEqual(images[0].shape,(160,96,3))
            with self.assertRaisesRegex(ValueError,'landscape'):
                next(frames(path))


if __name__ == '__main__':
    unittest.main()
