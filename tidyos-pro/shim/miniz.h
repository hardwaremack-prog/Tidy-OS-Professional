#pragma once
// The inflate part of miniz, done by zlib.
#include <zlib.h>
#include <string.h>
typedef unsigned char mz_uint8; typedef unsigned int mz_uint32;
typedef struct { z_stream z; int on; } tinfl_decompressor;
typedef enum { TINFL_STATUS_BAD_PARAM = -3, TINFL_STATUS_ADLER32_MISMATCH = -2, TINFL_STATUS_FAILED = -1, TINFL_STATUS_DONE = 0, TINFL_STATUS_NEEDS_MORE_INPUT = 1, TINFL_STATUS_HAS_MORE_OUTPUT = 2 } tinfl_status;
enum { TINFL_FLAG_PARSE_ZLIB_HEADER = 1, TINFL_FLAG_HAS_MORE_INPUT = 2, TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF = 4 };
#define TINFL_LZ_DICT_SIZE 32768
#define tinfl_init(r) memset((r), 0, sizeof(*(r)))
static inline tinfl_status tinfl_decompress(tinfl_decompressor * r, const mz_uint8 * in, size_t * inN, mz_uint8 *, mz_uint8 * out, size_t * outN, mz_uint32 flags)
{
  if (!r->on) { if (inflateInit2(&r->z, flags & TINFL_FLAG_PARSE_ZLIB_HEADER ? 15 : -15) != Z_OK) return TINFL_STATUS_FAILED; r->on = 1; }
  r->z.next_in = (Bytef *)in; r->z.avail_in = *inN; r->z.next_out = out; r->z.avail_out = *outN;
  int e = inflate(&r->z, Z_NO_FLUSH); *inN -= r->z.avail_in; *outN -= r->z.avail_out;
  if (e == Z_STREAM_END) { inflateEnd(&r->z); r->on = 0; return TINFL_STATUS_DONE; }
  if (e != Z_OK && e != Z_BUF_ERROR) { inflateEnd(&r->z); r->on = 0; return TINFL_STATUS_FAILED; }
  return r->z.avail_out ? TINFL_STATUS_NEEDS_MORE_INPUT : TINFL_STATUS_HAS_MORE_OUTPUT;
}
