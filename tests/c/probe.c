/* Test driver for a generated muse_pixel.c.
 * stdin, one pose per line:  mode t mode_t level happy working
 * stdout, one line per pose: frame rgb565_at_32_32 */
#include <stdio.h>
#include "muse_pixel.h"

int hayato_debug_frame(void);

int main(void)
{
    int mode, working;
    float t, mode_t, level, happy;
    muse_pixel_set_size(128);
    while (scanf("%d %f %f %f %f %d", &mode, &t, &mode_t, &level, &happy, &working) == 6) {
        muse_pose_t p = { (muse_mode_t)mode, t, mode_t, level, happy, (float)working };
        muse_pixel_render(&p);
        printf("%d %u\n", hayato_debug_frame(), (unsigned)muse_pixel_cell_rgb565(32, 32));
    }
    return 0;
}
