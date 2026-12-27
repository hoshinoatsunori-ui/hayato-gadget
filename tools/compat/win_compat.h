/* Forced include (-include) when building host tools with MinGW on Windows.
 * The SDK's tools/muse/anim.c calls POSIX mkdir(path, mode); MinGW's mkdir
 * takes only the path. Pull in the headers that declare it first, then map
 * the two-argument form onto _mkdir. */
#ifndef HAYATO_WIN_COMPAT_H
#define HAYATO_WIN_COMPAT_H
#ifdef _WIN32
#include <direct.h>
#include <io.h>
#include <sys/stat.h>
#define mkdir(path, mode) _mkdir(path)
#endif
#endif
