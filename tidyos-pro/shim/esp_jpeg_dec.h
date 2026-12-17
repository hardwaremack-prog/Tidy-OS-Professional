#pragma once
// Pictures' JPEG reader, done by libjpeg.
#include "esp_all.h"
#include <setjmp.h>
#include <jpeglib.h>
typedef struct { int output_type; } jpeg_dec_config_t; typedef enum { JPEG_ERR_OK = 0, JPEG_ERR_FAIL = -1 } jpeg_error_t; typedef struct { uint8_t * inbuf; int inbuf_len, inbuf_remain; uint8_t * outbuf; int out_size; } jpeg_dec_io_t; typedef struct { uint16_t width, height; } jpeg_dec_header_info_t;
struct ShimJpeg { jpeg_decompress_struct c; jpeg_error_mgr e; jmp_buf j; }; typedef ShimJpeg * jpeg_dec_handle_t;
#define DEFAULT_JPEG_DEC_CONFIG() { 0 }
static inline void shimJpegBad(j_common_ptr c) { longjmp(((ShimJpeg *)c->client_data)->j, 1); } static inline void shimJpegQuiet(j_common_ptr) {}
static inline jpeg_error_t jpeg_dec_open(jpeg_dec_config_t *, jpeg_dec_handle_t * h) { ShimJpeg * s = new ShimJpeg; s->c.err = jpeg_std_error(&s->e); jpeg_create_decompress(&s->c); s->c.client_data = s; s->e.error_exit = shimJpegBad; s->e.output_message = shimJpegQuiet; *h = s; return JPEG_ERR_OK; }
static inline jpeg_error_t jpeg_dec_parse_header(jpeg_dec_handle_t s, jpeg_dec_io_t * io, jpeg_dec_header_info_t * i) { if (setjmp(s->j)) return JPEG_ERR_FAIL; jpeg_mem_src(&s->c, io->inbuf, io->inbuf_len); if (jpeg_read_header(&s->c, TRUE) != JPEG_HEADER_OK) return JPEG_ERR_FAIL; s->c.out_color_space = JCS_RGB; i->width = s->c.image_width; i->height = s->c.image_height; return JPEG_ERR_OK; }
static inline jpeg_error_t jpeg_dec_get_outbuf_len(jpeg_dec_handle_t s, int * n) { int64_t v = (int64_t)s->c.image_width * s->c.image_height * 3; *n = v > 600000000 ? 0 : (int)v; return JPEG_ERR_OK; }
static inline jpeg_error_t jpeg_dec_process(jpeg_dec_handle_t s, jpeg_dec_io_t * io) { if (setjmp(s->j)) return JPEG_ERR_FAIL; jpeg_start_decompress(&s->c); while (s->c.output_scanline < s->c.output_height) { JSAMPROW r = io->outbuf + (size_t)s->c.output_scanline * s->c.output_width * 3; jpeg_read_scanlines(&s->c, &r, 1); } jpeg_finish_decompress(&s->c); return JPEG_ERR_OK; }
static inline jpeg_error_t jpeg_dec_close(jpeg_dec_handle_t s) { jpeg_destroy_decompress(&s->c); delete s; return JPEG_ERR_OK; }
