/*
 * Mesa 3-D graphics library
 * SPDX-License-Identifier: MIT
 *
 * The AIMapper struct layout below mirrors AOSP hardware/interfaces/graphics/
 * mapper/stable-c/include/android/hardware/graphics/mapper/IMapper.h
 * (Copyright Android Open Source Project, Apache-2.0) solely for C ABI interop.
 */

/*
 * IMapper5 stable-C backend, reached via the SP-HAL loader.
 *
 * The existing IMapper backends (u_gralloc_imapper{4,5}_api.cpp) go through
 * libui's C++ GraphicBufferMapper, so they need dep_android_ui / dep_android_mapper4.
 * A Mesa built with -Dandroid-stub=true never even probes for those (meson.build
 * pins them to null_dep), so a driver loaded into an app process — adrenotools,
 * emulators, Winlator-likes — always lands on u_gralloc_fallback.c and loses
 * YCbCr support, the real modifier, and the dataspace.
 *
 * libui itself reaches the vendor mapper through AIMapper_loadIMapper(), a plain
 * C entry point that android_load_sphal_library() can resolve from a non-vendor
 * process. This backend does that directly, so it needs only dlopen/dlsym.
 */

#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdalign.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef __ANDROID__
#include <sys/system_properties.h>
#endif

#include "drm-uapi/drm_fourcc.h"
#include "util/log.h"
#include "util/u_atomic.h"
#include "util/u_memory.h"

#include "u_gralloc_internal.h"

/* ---------------------------------------------------------------------------
 * AIMapper ABI. Mirrors AOSP IMapper.h; member order is load-bearing, so the
 * unused tail is kept (as void *) rather than truncated.
 * --------------------------------------------------------------------------- */

typedef struct AIMapperV5 {
   void *importBuffer;
   void *freeBuffer;
   void *getTransportSize;
   void *lock;
   void *unlock;
   void *flushLockedBuffer;
   void *rereadLockedBuffer;
   void *getMetadata;
   int32_t (*getStandardMetadata)(const native_handle_t *buffer,
                                  int64_t standardMetadataType, void *destBuffer,
                                  size_t destBufferSize);
   void *setMetadata;
   void *setStandardMetadata;
   void *listSupportedMetadataTypes;
   void *dumpBuffer;
   void *dumpAllBuffers;
   void *getReservedRegion;
} AIMapperV5;

typedef struct AIMapper {
   alignas(alignof(max_align_t)) uint32_t version;
   AIMapperV5 v5;
} AIMapper;

#define AIMAPPER_VERSION_5 5

/* StandardMetadataType.aidl */
#define SMT_LAYER_COUNT           5
#define SMT_PIXEL_FORMAT_FOURCC  7
#define SMT_PIXEL_FORMAT_MODIFIER 8
#define SMT_ALLOCATION_SIZE      10
#define SMT_COMPRESSION          12
#define SMT_CHROMA_SITING        14
#define SMT_PLANE_LAYOUTS        15
#define SMT_DATASPACE            17

/* Dataspace bit fields */
#define DS_STANDARD_MASK  (63u << 16)
#define DS_STANDARD_BT709 (1u << 16)
#define DS_STANDARD_BT2020        (6u << 16)
#define DS_STANDARD_BT2020_CL     (7u << 16)
#define DS_RANGE_MASK    (7u << 27)
#define DS_RANGE_FULL    (1u << 27)

/* ChromaSiting.aidl */
#define CHROMA_SITING_COSITED_HORIZONTAL 3
#define CHROMA_SITING_COSITED_VERTICAL   4
#define CHROMA_SITING_COSITED_BOTH       5

struct aimapper_gralloc {
   struct u_gralloc base;
   void *mapper_lib;
   AIMapper *mapper;
};

/* ---------------------------------------------------------------------------
 * Metadata decoding.
 *
 * Every value is framed: an int64 name length, the type-name bytes, an int64
 * type id, then the payload. Nothing is padded, so the payload is not naturally
 * aligned — read through memcpy only.
 * --------------------------------------------------------------------------- */

struct md_reader {
   const uint8_t *p;
   const uint8_t *end;
   bool ok;
};

static bool
md_take(struct md_reader *r, void *dst, size_t n)
{
   if (!r->ok || (size_t)(r->end - r->p) < n) {
      r->ok = false;
      return false;
   }
   if (dst)
      memcpy(dst, r->p, n);
   r->p += n;
   return true;
}

static int64_t
md_i64(struct md_reader *r)
{
   int64_t v = 0;
   md_take(r, &v, sizeof(v));
   return v;
}

/* Copies a length-prefixed string out, NUL-terminated and truncated to fit. */
static void
md_take_str(struct md_reader *r, char *out, size_t out_size)
{
   int64_t len = md_i64(r);
   if (len < 0 || len > (r->end - r->p)) {
      r->ok = false;
      if (out_size)
         out[0] = '\0';
      return;
   }
   size_t copy = (size_t) len < out_size - 1 ? (size_t) len : out_size - 1;
   if (out_size) {
      memcpy(out, r->p, copy);
      out[copy] = '\0';
   }
   md_take(r, NULL, (size_t) len);
}

/* Skips a length-prefixed string. */
static void
md_skip_str(struct md_reader *r)
{
   int64_t len = md_i64(r);
   if (len < 0 || len > (r->end - r->p)) {
      r->ok = false;
      return;
   }
   md_take(r, NULL, (size_t)len);
}

/* Consumes the [name][type] frame and checks the type id matches. */
static bool
md_header(struct md_reader *r, int64_t expect_type)
{
   md_skip_str(r);
   return r->ok && md_i64(r) == expect_type && r->ok;
}

/* Fetches one metadata value into buf. Returns payload byte count, or < 0. */
static int32_t
md_fetch(struct aimapper_gralloc *gr, const native_handle_t *handle,
         int64_t type, void *buf, size_t buf_size)
{
   int32_t n = gr->mapper->v5.getStandardMetadata(handle, type, buf, buf_size);
   if (n < 0 || (size_t)n > buf_size)
      return -1;
   return n;
}

/* Scalars are small; one stack buffer covers header + value comfortably. */
static bool
md_scalar(struct aimapper_gralloc *gr, const native_handle_t *handle,
          int64_t type, void *out, size_t out_size)
{
   uint8_t buf[160];
   int32_t n = md_fetch(gr, handle, type, buf, sizeof(buf));
   if (n < 0)
      return false;

   struct md_reader r = {buf, buf + n, true};
   if (!md_header(&r, type))
      return false;

   return md_take(&r, out, out_size);
}

/* ---------------------------------------------------------------------------
 * ops
 * --------------------------------------------------------------------------- */

/* Reads StandardMetadataType::COMPRESSION, an ExtendableType (name + value).
 * Returns true if the mapper answered, filling name/value. This is the standard,
 * vendor-neutral way to ask whether a buffer is compressed - preferable to
 * inferring it from the plane layout, provided the vendor actually populates it.
 */
static bool
md_compression(struct aimapper_gralloc *gr, const native_handle_t *handle,
               char *name, size_t name_size, int64_t *value)
{
   uint8_t buf[256];
   int32_t n = md_fetch(gr, handle, SMT_COMPRESSION, buf, sizeof(buf));
   if (n < 0)
      return false;

   struct md_reader r = {buf, buf + n, true};
   if (!md_header(&r, SMT_COMPRESSION))
      return false;

   md_take_str(&r, name, name_size);
   *value = md_i64(&r);

   return r.ok;
}

static int
drm_fourcc_logical_planes(uint32_t fourcc)
{
   switch (fourcc) {
   case DRM_FORMAT_NV12:
   case DRM_FORMAT_NV21:
   case DRM_FORMAT_NV16:
   case DRM_FORMAT_NV61:
   case DRM_FORMAT_NV24:
   case DRM_FORMAT_NV42:
   case DRM_FORMAT_P010:
   case DRM_FORMAT_P012:
   case DRM_FORMAT_P016:
   case DRM_FORMAT_P210:
      return 2;
   case DRM_FORMAT_YUV420:
   case DRM_FORMAT_YVU420:
   case DRM_FORMAT_YUV422:
   case DRM_FORMAT_YVU422:
   case DRM_FORMAT_YUV444:
   case DRM_FORMAT_YVU444:
      return 3;
   default:
      return 1;
   }
}

/* PlaneLayoutComponentType.aidl */
#define PLCT_Y  1
#define PLCT_CB 2
#define PLCT_CR 4

struct plane_comp_summary {
   bool has_y, has_cb, has_cr;
   int64_t y_bits, y_inc;
   int64_t cb_off, cr_off;
   int64_t h_sub, v_sub;
};

static uint32_t
infer_yuv_fourcc_from_planes(int64_t num_planes,
                             const struct plane_comp_summary *ps)
{
   if (num_planes < 2 || !ps[0].has_y)
      return 0;

   /* 2-plane semi-planar YCbCr, or 4-plane QTI UBWC in either grouped
    * [Y_data, UV_data, Y_meta, UV_meta] or interleaved [Y_data, Y_meta,
    * UV_data, UV_meta] order.
    */
   int uv = -1;
   if (num_planes == 2 && ps[1].has_cb && ps[1].has_cr)
      uv = 1;
   else if (num_planes == 4 && ps[1].has_cb && ps[1].has_cr)
      uv = 1;
   else if (num_planes == 4 && ps[2].has_cb && ps[2].has_cr)
      uv = 2;

   if (uv > 0) {
      /* P010 stores 10-bit Y in the top 10 bits of a 16-bit container
       * (sizeInBits == 10 && sampleIncrementInBits == 16). Requiring BOTH
       * avoids misidentifying packed 10-bit TP10 as P010 (audit C17).
       */
      bool is_10bit = (ps[0].y_bits == 10 && ps[0].y_inc == 16);
      if (ps[uv].h_sub == 2 && ps[uv].v_sub == 2) {
         if (is_10bit)
            return DRM_FORMAT_P010;
         return (ps[uv].cr_off < ps[uv].cb_off) ? DRM_FORMAT_NV21 : DRM_FORMAT_NV12;
      }
      if (ps[uv].h_sub == 2 && ps[uv].v_sub == 1) {
         if (is_10bit)
            return DRM_FORMAT_P210;
         return (ps[uv].cr_off < ps[uv].cb_off) ? DRM_FORMAT_NV61 : DRM_FORMAT_NV16;
      }
   }

   /* 3-plane planar 4:2:0 YCbCr */
   if (num_planes == 3 && ps[1].h_sub == 2 && ps[1].v_sub == 2) {
      if (ps[1].has_cb && ps[2].has_cr)
         return DRM_FORMAT_YUV420;
      if (ps[1].has_cr && ps[2].has_cb)
         return DRM_FORMAT_YVU420;
   }

   return 0;
}

static int
aimapper_get_buffer_basic_info(struct u_gralloc *gralloc,
                               struct u_gralloc_buffer_handle *hnd,
                               struct u_gralloc_buffer_basic_info *out)
{
   struct aimapper_gralloc *gr = (struct aimapper_gralloc *)gralloc;

   if (!hnd->handle) {
      mesa_logw("aimapper: FAIL null handle");
      return -EINVAL;
   }

   uint32_t fourcc = 0;
   if (!md_scalar(gr, hnd->handle, SMT_PIXEL_FORMAT_FOURCC, &fourcc,
                  sizeof(fourcc))) {
      mesa_logw("aimapper: PIXEL_FORMAT_FOURCC unavailable");
      return -EINVAL;
   }

   uint64_t modifier = 0;
   if (md_scalar(gr, hnd->handle, SMT_PIXEL_FORMAT_MODIFIER, &modifier,
                 sizeof(modifier)))
      out->modifier = modifier;
   else
      /* Default to LINEAR rather than INVALID when the modifier query fails
       * so Turnip does not assume tiled+UBWC on an unknown buffer (audit C17).
       */
      out->modifier = DRM_FORMAT_MOD_LINEAR;

   uint64_t alloc_size = 0;
   if (md_scalar(gr, hnd->handle, SMT_ALLOCATION_SIZE, &alloc_size,
                 sizeof(alloc_size)))
      out->alloc_size = alloc_size;

   /* Plane layouts: [numPlanes] then per plane [numComponents]
    * [component: name-string, int64 type, int64 offsetInBits, int64 sizeInBits] * n
    * followed by 8 int64 plane fields, of which we want offsetInBytes,
    * sampleIncrementInBits, strideInBytes, and chroma subsampling.
    */
   int32_t need = gr->mapper->v5.getStandardMetadata(hnd->handle,
                                                     SMT_PLANE_LAYOUTS, NULL, 0);
   if (need <= 0) {
      mesa_logw("aimapper: PLANE_LAYOUTS unavailable (%d)", need);
      return -EINVAL;
   }

   /* Everything the gotos skip past is declared up front, so no jump crosses an
    * initialisation.
    */
   uint8_t *buf = NULL;
   int ret = -EINVAL;
   int32_t got = 0;
   int64_t num_planes = 0;
   struct md_reader r = {NULL, NULL, false};
   struct plane_comp_summary ps[4];
   memset(ps, 0, sizeof(ps));

   buf = MALLOC(need);
   if (!buf) {
      mesa_logw("aimapper: FAIL malloc %d", need);
      return -ENOMEM;
   }

   got = md_fetch(gr, hnd->handle, SMT_PLANE_LAYOUTS, buf, need);
   if (got < 0) {
      mesa_logw("aimapper: FAIL PLANE_LAYOUTS fetch (need=%d got=%d)", need, got);
      goto out_free;
   }

   r = (struct md_reader){buf, buf + got, true};
   if (!md_header(&r, SMT_PLANE_LAYOUTS)) {
      mesa_logw("aimapper: FAIL PLANE_LAYOUTS header framing (%d bytes)", got);
      goto out_free;
   }

   num_planes = md_i64(&r);
   if (!r.ok || num_planes <= 0 || num_planes > 4) {
      mesa_logw("aimapper: implausible plane count %" PRId64, num_planes);
      goto out_free;
   }

   for (int64_t i = 0; i < num_planes && r.ok; i++) {
      int64_t num_components = md_i64(&r);
      if (!r.ok || num_components < 0 || num_components > 16) {
         mesa_logw("aimapper: FAIL plane %" PRId64 " component count %" PRId64
                   " (ok=%d)", i, num_components, (int) r.ok);
         goto out_free;
      }

      for (int64_t j = 0; j < num_components && r.ok; j++) {
         md_skip_str(&r);                         /* component type name */
         int64_t ctype = md_i64(&r);              /* component type value */
         int64_t off_bits = md_i64(&r);           /* offsetInBits */
         int64_t sz_bits = md_i64(&r);            /* sizeInBits */
         if (ctype == PLCT_Y && sz_bits > 0) {
            ps[i].has_y = true;
            ps[i].y_bits = sz_bits;
         } else if (ctype == PLCT_CB && sz_bits > 0) {
            ps[i].has_cb = true;
            ps[i].cb_off = off_bits;
         } else if (ctype == PLCT_CR && sz_bits > 0) {
            ps[i].has_cr = true;
            ps[i].cr_off = off_bits;
         }
      }

      int64_t offset_bytes = md_i64(&r);
      int64_t inc_bits = md_i64(&r);              /* sampleIncrementInBits */
      int64_t stride_bytes = md_i64(&r);
      md_i64(&r);                                 /* widthInSamples */
      md_i64(&r);                                 /* heightInSamples */
      int64_t total_size = md_i64(&r);            /* totalSizeInBytes */
      int64_t h_sub = md_i64(&r);                 /* horizontalSubsampling */
      int64_t v_sub = md_i64(&r);                 /* verticalSubsampling */

      if (!r.ok) {
         mesa_logw("aimapper: FAIL plane %" PRId64 " field decode ran short", i);
         goto out_free;
      }

      /* Validate int64 offset/stride/total_size before narrowing (audit m6 / n6). */
      if (offset_bytes < 0 || offset_bytes > INT_MAX ||
          stride_bytes < 0 || stride_bytes > INT_MAX ||
          total_size < 0 ||
          (alloc_size > 0 &&
           ((uint64_t)offset_bytes >= alloc_size ||
            (uint64_t)stride_bytes > alloc_size ||
            (uint64_t)total_size > alloc_size ||
            (uint64_t)offset_bytes > alloc_size - (uint64_t)total_size))) {
         mesa_logw("aimapper: FAIL plane %" PRId64 " out-of-range offset=%" PRId64
                   " stride=%" PRId64 " total_size=%" PRId64 " alloc_size=%" PRIu64,
                   i, offset_bytes, stride_bytes, total_size, alloc_size);
         goto out_free;
      }

      ps[i].y_inc = inc_bits;
      ps[i].h_sub = h_sub;
      ps[i].v_sub = v_sub;
      out->offsets[i] = (int)offset_bytes;
      out->strides[i] = (int)stride_bytes;
   }

   /* QTI's mapper returns fourcc=0 for both UBWC swapchain buffers and flexible
    * HAL_PIXEL_FORMAT_YCbCr_420_888 (0x23) buffers, and misreports 10-bit P010
    * (0x36) as DRM_FORMAT_NV12. Infer the true YCbCr fourcc from PLANE_LAYOUTS
    * components first, then fall back to get_fourcc_from_hal_format().
    */
   uint32_t inferred_yuv = infer_yuv_fourcc_from_planes(num_planes, ps);
   if (fourcc == 0) {
      if (inferred_yuv != 0) {
         fourcc = inferred_yuv;
      } else {
         int derived = get_fourcc_from_hal_format(hnd->hal_format);
         if (derived == -1) {
            mesa_logw("aimapper: no fourcc from mapper and none for hal_format %d",
                      hnd->hal_format);
            goto out_free;
         }
         fourcc = (uint32_t) derived;
      }
   } else if (inferred_yuv != 0 && inferred_yuv != fourcc) {
      /* Correct QTI P010-reported-as-NV12 or NV21/NV12 chroma order mismatch */
      if ((fourcc == DRM_FORMAT_NV12 || fourcc == DRM_FORMAT_NV21) &&
          (inferred_yuv == DRM_FORMAT_P010 || inferred_yuv == DRM_FORMAT_P210 ||
           inferred_yuv == DRM_FORMAT_NV12 || inferred_yuv == DRM_FORMAT_NV21)) {
         fourcc = inferred_yuv;
      }
   }

   out->drm_fourcc = fourcc;
   out->num_planes = (int)num_planes;

   /* QTI's mapper describes a single-plane UBWC buffer as TWO planes with the
    * metadata plane FIRST in the allocation (offset 0) and the pixel data after
    * it, while reporting modifier LINEAR regardless. Mesa's generic path then
    * rejects the buffer as disjoint, because it treats any plane n>0 sitting at
    * offset 0 as a separate allocation (vk_android.c
    * vk_gralloc_to_drm_explicit_layout).
    *
    * Observed on an A840, 1216x2688 RGBA8888:
    *   plane[0] offset=86016 stride=4864   <- data (4864 = 1216 * 4)
    *   plane[1] offset=0     stride=128    <- UBWC metadata (128 * 672 = 86016)
    *
    * Collapse single-plane UBWC descriptions to the 1-plane compressed layout
    * Turnip expects, while preserving multi-plane YCbCr formats (e.g. NV12 /
    * P010), which need 2 planes (collapsing 4-plane [Y_data, Y_meta, UV_data,
    * UV_meta] pairs into 2 planes when QTI reports metadata planes separately).
    */
   char compr_name[128] = "";
   int64_t compr_value = 0;
   bool have_compr = md_compression(gr, hnd->handle, compr_name,
                                    sizeof(compr_name), &compr_value);

   /* Standard metadata first. "android.hardware.graphics.common.Compression"
    * with value 0 is NONE; any other name is a vendor compression scheme.
    */
   bool compr_says_compressed =
      have_compr &&
      (compr_value != 0 ||
       strcmp(compr_name,
              "android.hardware.graphics.common.Compression") != 0);

   int logical_planes = drm_fourcc_logical_planes(fourcc);

   /* Fallback: QTI's mapper has already been observed lying about this buffer
    * (modifier=LINEAR, fourcc=0 on a demonstrably UBWC allocation), so if the
    * standard query is unhelpful, fall back to the layout signature.
    */
   bool single_plane_ubwc_sig =
      logical_planes == 1 && num_planes == 2 &&
      out->offsets[1] == 0 && out->offsets[0] > 0 &&
      out->strides[1] < out->strides[0];

   bool two_plane_ubwc_sig =
      logical_planes == 2 && num_planes == 4 &&
      out->offsets[1] == 0 && out->offsets[0] > 0 &&
      out->strides[1] < out->strides[0] &&
      out->offsets[3] > 0 && out->offsets[2] > out->offsets[3] &&
      out->strides[3] < out->strides[2];

   /* QTI AIMapper5 on Adreno 7xx reports NV12 UBWC in grouped order:
    *   plane[0] = Y data  (offset=4096,  stride=256)
    *   plane[1] = UV data (offset=73728, stride=256)
    *   plane[2] = Y meta  (offset=0,     stride=64)
    *   plane[3] = UV meta (offset=69632, stride=64)
    * Collapse to the 2-plane QCOM_COMPRESSED layout Turnip expects
    * (Y base = Y meta @ 0 with Y data stride; UV base = UV meta with UV data stride).
    */
   bool two_plane_ubwc_grouped =
      logical_planes == 2 && num_planes == 4 &&
      out->offsets[2] == 0 && out->offsets[0] > 0 &&
      out->strides[2] < out->strides[0] &&
      out->offsets[3] > out->offsets[0] &&
      out->offsets[1] > out->offsets[3] &&
      out->strides[3] < out->strides[1];

   if (logical_planes == 1 && (compr_says_compressed || single_plane_ubwc_sig)) {
      static int logged_ubwc;
      if (!p_atomic_xchg(&logged_ubwc, 1)) {
         if (num_planes >= 2) {
            mesa_logi("aimapper: compressed layout detected via %s "
                      "(meta stride=%d @%d, data stride=%d @%d) - "
                      "collapsing to 1 compressed plane",
                      compr_says_compressed ? "COMPRESSION metadata"
                                            : "plane signature",
                      out->strides[1], out->offsets[1],
                      out->strides[0], out->offsets[0]);
         } else {
            mesa_logi("aimapper: compressed single-plane layout detected via "
                      "COMPRESSION metadata (stride=%d @%d)",
                      out->strides[0], out->offsets[0]);
         }
      }

      out->offsets[0] = 0;
      for (int k = 1; k < 4; k++) {
         out->offsets[k] = 0;
         out->strides[k] = 0;
      }
      out->num_planes = 1;
      num_planes = 1;
      out->modifier = DRM_FORMAT_MOD_QCOM_COMPRESSED;
   } else if (two_plane_ubwc_sig) {
      static int logged_yuv_ubwc;
      if (!p_atomic_xchg(&logged_yuv_ubwc, 1)) {
         mesa_logi("aimapper: 2-plane YCbCr UBWC layout detected "
                   "(Y stride=%d @%d, UV stride=%d @%d) - collapsing to 2 planes",
                   out->strides[0], out->offsets[1],
                   out->strides[2], out->offsets[3]);
      }

      out->offsets[0] = 0;
      /* out->strides[0] already holds Y data stride */
      out->offsets[1] = out->offsets[3];
      out->strides[1] = out->strides[2];
      out->offsets[2] = 0;
      out->strides[2] = 0;
      out->offsets[3] = 0;
      out->strides[3] = 0;
      out->num_planes = 2;
      num_planes = 2;
      out->modifier = DRM_FORMAT_MOD_QCOM_COMPRESSED;
   } else if (two_plane_ubwc_grouped) {
      static int logged_yuv_ubwc_grouped;
      if (!p_atomic_xchg(&logged_yuv_ubwc_grouped, 1)) {
         mesa_logi("aimapper: 2-plane grouped YCbCr UBWC layout detected "
                   "(Y meta@%d data@%d stride=%d, UV meta@%d data@%d stride=%d) - "
                   "collapsing to 2 planes",
                   out->offsets[2], out->offsets[0], out->strides[0],
                   out->offsets[3], out->offsets[1], out->strides[1]);
      }

      out->offsets[0] = 0;
      /* out->strides[0] already holds Y data stride */
      out->offsets[1] = out->offsets[3];
      /* out->strides[1] already holds UV data stride */
      out->offsets[2] = 0;
      out->strides[2] = 0;
      out->offsets[3] = 0;
      out->strides[3] = 0;
      out->num_planes = 2;
      num_planes = 2;
      out->modifier = DRM_FORMAT_MOD_QCOM_COMPRESSED;
   } else if (logical_planes > 1 && compr_says_compressed) {
      /* Multi-plane YCbCr already reported with its logical plane count; keep
       * all planes intact and record the QCOM compressed modifier if the
       * mapper omitted it or used QTI's downstream QCOM_DX|COMPRESSED bitmask.
       */
      if (out->modifier == DRM_FORMAT_MOD_INVALID ||
          out->modifier == DRM_FORMAT_MOD_LINEAR ||
          out->modifier == DRM_FORMAT_MOD_QCOM_TILED2 ||
          out->modifier == DRM_FORMAT_MOD_QCOM_TILED3)
         out->modifier = DRM_FORMAT_MOD_QCOM_COMPRESSED;
   } else if ((fourcc == DRM_FORMAT_P010 || fourcc == DRM_FORMAT_P210) &&
              num_planes == 2 && !compr_says_compressed &&
              out->modifier == DRM_FORMAT_MOD_QCOM_TILED2) {
      /* QTI's Android gralloc encodes linear 10-bit P010 as FOURCC='NV12' +
       * downstream DRM_FORMAT_MOD_QCOM_DX (fourcc_mod_code(QCOM, 2), which
       * aliases upstream DRM_FORMAT_MOD_QCOM_TILED2) with COMPRESSION=0 and
       * 2 linear planes (verified bit-exact at 16-bit vs OEM for CPU, GPU_ONLY,
       * and VIDEO_DECODER usages). Normalize uncompressed 2-plane P010 to
       * LINEAR so Turnip does not treat it as tiled+UBWC.
       */
      out->modifier = DRM_FORMAT_MOD_LINEAR;
   }

   for (int64_t k = num_planes; k < 4; k++) {
      out->offsets[k] = 0;
      out->strides[k] = 0;
   }

   /* Plane layouts carry no fds. Mirror upstream u_gralloc_imapper5_api.cpp:
    * a non-zero offset for plane i>0 means plane i shares the same DMA-BUF fd
    * as the preceding plane; only offset==0 for plane i>0 indicates a separate
    * disjoint DMA-BUF fd. Critically, QTI gralloc always puts its private
    * metadata buffer in handle->data[1] (numFds==2 even for contiguous NV12/
    * NV21/P010), so blindly indexing data[i] binds the metadata fd as chroma!
    */
   if (hnd->handle->numFds == 0) {
      mesa_logw("aimapper: FAIL handle has no fds");
      goto out_free;
   }

   int fd_index = 0;
   for (int64_t i = 0; i < num_planes; i++) {
      if (out->offsets[i] == 0 && i > 0)
         fd_index++;
      if (fd_index >= hnd->handle->numFds) {
         mesa_logw("aimapper: FAIL fd_index %d >= numFds %d",
                   fd_index, hnd->handle->numFds);
         goto out_free;
      }
      out->fds[i] = hnd->handle->data[fd_index];
   }

   /* vk_gralloc_to_drm_explicit_layout() derives a multi-layer image's
    * arrayPitch from alloc_size / layer_count (mesa b3bb742f, d850d2ef). It
    * only does so when layer_count > 1 && alloc_size > 0, so leaving these at
    * zero when the mapper declines to answer is safe - it just falls back to
    * the single-layer path.
    */
   uint64_t layer_count = 0;
   if (md_scalar(gr, hnd->handle, SMT_LAYER_COUNT, &layer_count,
                 sizeof(layer_count)))
      out->layer_count = layer_count;

   ret = 0;

out_free:
   FREE(buf);
   return ret;
}

static int
aimapper_get_buffer_color_info(struct u_gralloc *gralloc,
                               struct u_gralloc_buffer_handle *hnd,
                               struct u_gralloc_buffer_color_info *out)
{
   struct aimapper_gralloc *gr = (struct aimapper_gralloc *)gralloc;

   if (!hnd->handle)
      return -EINVAL;

   /* Defaults match u_gralloc.c's when a backend has no color op at all. */
   out->yuv_color_space = __DRI_YUV_COLOR_SPACE_ITU_REC601;
   out->sample_range = __DRI_YUV_NARROW_RANGE;
   out->horizontal_siting = __DRI_YUV_CHROMA_SITING_0_5;
   out->vertical_siting = __DRI_YUV_CHROMA_SITING_0_5;

   uint32_t dataspace = 0;
   if (md_scalar(gr, hnd->handle, SMT_DATASPACE, &dataspace,
                 sizeof(dataspace))) {
      switch (dataspace & DS_STANDARD_MASK) {
      case DS_STANDARD_BT709:
         out->yuv_color_space = __DRI_YUV_COLOR_SPACE_ITU_REC709;
         break;
      case DS_STANDARD_BT2020:
      case DS_STANDARD_BT2020_CL:
         out->yuv_color_space = __DRI_YUV_COLOR_SPACE_ITU_REC2020;
         break;
      default:
         break;
      }

      if ((dataspace & DS_RANGE_MASK) == DS_RANGE_FULL)
         out->sample_range = __DRI_YUV_FULL_RANGE;
   }

   /* ChromaSiting is an ExtendableType: a name string then an int64 value. */
   uint8_t buf[160];
   int32_t n = md_fetch(gr, hnd->handle, SMT_CHROMA_SITING, buf, sizeof(buf));
   if (n > 0) {
      struct md_reader r = {buf, buf + n, true};
      if (md_header(&r, SMT_CHROMA_SITING)) {
         md_skip_str(&r); /* ExtendableType.name */
         int64_t siting = md_i64(&r);
         if (r.ok) {
            switch (siting) {
            case CHROMA_SITING_COSITED_HORIZONTAL:
               out->horizontal_siting = __DRI_YUV_CHROMA_SITING_0;
               break;
            case CHROMA_SITING_COSITED_VERTICAL:
               out->vertical_siting = __DRI_YUV_CHROMA_SITING_0;
               break;
            case CHROMA_SITING_COSITED_BOTH:
               out->horizontal_siting = __DRI_YUV_CHROMA_SITING_0;
               out->vertical_siting = __DRI_YUV_CHROMA_SITING_0;
               break;
            default:
               break;
            }
         }
      }
   }

   return 0;
}

static int
destroy(struct u_gralloc *gralloc)
{
   struct aimapper_gralloc *gr = (struct aimapper_gralloc *)gralloc;

   /* The mapper is owned by the vendor library; only the handle is ours.
    * Leave it loaded — unloading an SP-HAL under a live driver is not worth
    * the risk for a process-lifetime singleton.
    */
   FREE(gr);

   return 0;
}

/* ---------------------------------------------------------------------------
 * create
 * --------------------------------------------------------------------------- */

typedef void *(*sphal_load_fn)(const char *name, int flag);
typedef int32_t (*load_imapper_fn)(AIMapper **outImplementation);

static void *
try_load_mapper_so(sphal_load_fn sphal, const char *soname,
                   load_imapper_fn *out_load)
{
   void *lib = sphal(soname, RTLD_NOW);
   if (!lib)
      return NULL;

   load_imapper_fn fn = (load_imapper_fn)dlsym(lib, "AIMapper_loadIMapper");
   if (fn) {
      *out_load = fn;
      return lib;
   }

   dlclose(lib);
   return NULL;
}

/* Prefer the platform's configured gralloc mapper suffix before falling back
 * to scanning /vendor/lib{64,}/hw (audit C17).
 */
static void *
load_vendor_mapper(sphal_load_fn sphal, load_imapper_fn *out_load)
{
#ifdef __ANDROID__
   char prop[PROP_VALUE_MAX] = { 0 };
   if (__system_property_get("ro.hardware.gralloc", prop) > 0 && prop[0] != '\0') {
      char soname[PROP_VALUE_MAX + 16];
      snprintf(soname, sizeof(soname), "mapper.%s.so", prop);
      void *lib = try_load_mapper_so(sphal, soname, out_load);
      if (lib)
         return lib;
   }
#endif

   static const char *const preferred[] = {
      "mapper.qti.so",
      "mapper.minigbm_msm.so",
   };
   for (unsigned i = 0; i < ARRAY_SIZE(preferred); i++) {
      void *lib = try_load_mapper_so(sphal, preferred[i], out_load);
      if (lib)
         return lib;
   }

   static const char *const dirs[] = {"/vendor/lib64/hw", "/vendor/lib/hw"};

   for (unsigned d = 0; d < ARRAY_SIZE(dirs); d++) {
      DIR *dir = opendir(dirs[d]);
      if (!dir)
         continue;

      struct dirent *ent;
      while ((ent = readdir(dir))) {
         if (strncmp(ent->d_name, "mapper.", 7) != 0)
            continue;
         size_t len = strlen(ent->d_name);
         if (len < 4 || strcmp(ent->d_name + len - 3, ".so") != 0)
            continue;

         void *lib = try_load_mapper_so(sphal, ent->d_name, out_load);
         if (lib) {
            closedir(dir);
            return lib;
         }
      }
      closedir(dir);
   }

   return NULL;
}

struct u_gralloc *
u_gralloc_aimapper_create(void)
{
   /* libvndksupport is the sanctioned route for a non-vendor process to load a
    * same-process vendor HAL; the Android Vulkan loader uses it for exactly
    * this. Without it we have no business touching /vendor libraries.
    */
   void *vndk = dlopen("libvndksupport.so", RTLD_NOW);
   if (!vndk)
      return NULL;

   sphal_load_fn sphal =
      (sphal_load_fn)dlsym(vndk, "android_load_sphal_library");
   if (!sphal) {
      dlclose(vndk);
      return NULL;
   }

   load_imapper_fn load = NULL;
   void *lib = load_vendor_mapper(sphal, &load);
   if (!lib) {
      dlclose(vndk);
      return NULL;
   }

   AIMapper *mapper = NULL;
   if (load(&mapper) != 0 || !mapper) {
      dlclose(lib);
      dlclose(vndk);
      return NULL;
   }

   if (mapper->version < AIMAPPER_VERSION_5) {
      mesa_logw("aimapper: version %u is below 5, declining", mapper->version);
      dlclose(lib);
      dlclose(vndk);
      return NULL;
   }

   if (!mapper->v5.getStandardMetadata) {
      dlclose(lib);
      dlclose(vndk);
      return NULL;
   }

   struct aimapper_gralloc *gr = CALLOC_STRUCT(aimapper_gralloc);
   if (!gr) {
      dlclose(lib);
      dlclose(vndk);
      return NULL;
   }

   gr->mapper_lib = lib;
   gr->mapper = mapper;

   gr->base.ops.get_buffer_basic_info = aimapper_get_buffer_basic_info;
   gr->base.ops.get_buffer_color_info = aimapper_get_buffer_color_info;
   gr->base.ops.destroy = destroy;

   mesa_logi("Using IMapper v5 stable-C API via SP-HAL");

   return &gr->base;
}
