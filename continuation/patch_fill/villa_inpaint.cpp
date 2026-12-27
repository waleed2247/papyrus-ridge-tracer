// Bridge for the separately obtained volume-cartographer inpainting baseline.
// No upstream source included. Build locally against the pinned upstream version.
#include <vc/core/util/InpaintSurface.hpp>
#include <opencv2/core.hpp>
#include <exception>

extern "C" int villa_inpaint(float* xyz, int rows, int cols) noexcept
{
    if (!xyz || rows < 3 || cols < 3) return -1;
    try {
        cv::Mat_<cv::Vec3f> tile(rows, cols, reinterpret_cast<cv::Vec3f*>(xyz));
        return vc::core::util::inpaintSurfaceHoles(tile);
    } catch (...) {
        return -2;
    }
}
