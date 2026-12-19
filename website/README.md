# Ghost landing page

Run this command at the repository root and open [the local site](http://127.0.0.1:4173/).

```powershell
python -m http.server 4173 --bind 127.0.0.1 --directory website
```

The static site uses local images and fonts. The **Get Ghost** links point to the public source archive and the laptop setup guide. The hero respects reduced motion and includes a pause control.

The three standalone players in `demos/` load on demand. Each uses cropped and reconstructed stereo footage from [Humyn Labs](https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The short examples open at half speed. Drag to orbit or use the camera buttons to inspect the recorded images. Escape closes the dialog.

The [design notes](DESIGN.md) describe the typography, artwork and references.
