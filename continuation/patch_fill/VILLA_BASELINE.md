## Optional Volume Cartographer baseline

The comparison calls the inpainting kernel behind [vc_tifxyz2obj --inpaint](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/apps/src/vc_tifxyz2obj.cpp#L234). This optional export setting is [off by default](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/apps/src/vc_tifxyz2obj.cpp#L344). The benchmark calls the original kernel on a masked XYZ tile, without running the OBJ converter, interface or GrowPatch.

[Volume Cartographer source](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/core/src/InpaintSurface.cpp#L219) uses four-neighbour diffusion followed by a harmonic initialization and Ceres refinement of the missing cells only. It fixes the two-cell rim and penalizes spacing errors and bending in each grid direction. We use the [unchanged defaults](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/core/include/vc/core/util/InpaintSurface.hpp#L26), including estimated grid spacing and an iteration cap of 2,000. A 7 × 7 isolated hole with a complete two-cell rim has the same 11 × 11 optimization region as the full mesh would provide.

To build on Debian 13 with g++, curl, libceres-dev, libopencv-core-dev and libopencv-imgproc-dev installed, run the following in this directory.

    bash build_villa.sh
    python -c 'from villa_inpaint import fill'

The script fetches two upstream files at the pinned Git revision, checks both SHA-256 digests and builds libvilla_inpaint.so locally. See the upstream [GPLv3 licence](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/LICENSE). Keep the generated library out of the project release. Tested with Ceres 2.2.0, Eigen 3.4.0 and OpenCV 4.10.0 on x86-64 Linux. Solver and library versions can change numerical results.

From Python call `villa_inpaint.fill(tile)` on an 11 × 11 × 3 XYZ array in scan voxels. The wrapper allocates a new float32 tile and copies only the two-cell rim. It fills the interior through the upstream solver and checks the return count, output finiteness and that the rim remains unchanged. The returned 11 × 11 × 3 array includes the fixed rim. A filled cell is a proposal, with no guarantee of sheet identity.
