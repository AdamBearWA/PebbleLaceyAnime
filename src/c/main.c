#include <pebble.h>

// Lacey Anime: a Pebble Time 2 (emery, 200x228) watchface.
// A diagonal "manga panel" background, a chibi hero and a snack, both of
// which change with the time of day along with the colour scheme.

typedef struct {
  uint8_t from_hour;      // slot starts at this hour (inclusive)
  uint32_t hero;          // resource id of the hero
  uint32_t food;          // resource id of the snack
  uint32_t top, bottom;   // panel colours (hex)
  uint32_t stripe, streak, focus;
  bool stars;
} Slot;

// Slots are packed into waking hours (roughly 07:00 to 20:00) so all five get seen.
// The lower panel stays black all day so the sprites (which carry a white
// sticker border) never blend into it; the top panel and line colours change.
static const Slot SLOTS[] = {
  {5,  RESOURCE_ID_IMAGE_BAKUGO,    RESOURCE_ID_IMAGE_ONIGIRI, 0xFFAA00, 0x000000, 0xFF0000, 0xFFFF55, 0xFFFF00, false},
  {10, RESOURCE_ID_IMAGE_KIRISHIMA, RESOURCE_ID_IMAGE_RAMEN,   0xFF5500, 0x000000, 0xFFFF00, 0xFFAA00, 0xFFAA00, false},
  {13, RESOURCE_ID_IMAGE_SHOTO,     RESOURCE_ID_IMAGE_DANGO,   0xFF0055, 0x000000, 0x00FFFF, 0xFF55AA, 0x00FFFF, false},
  {16, RESOURCE_ID_IMAGE_DEKU,      RESOURCE_ID_IMAGE_SUSHI,   0xFF0000, 0x000000, 0xFFFFFF, 0xFF5555, 0xFF0000, false},
  {18, RESOURCE_ID_IMAGE_OCHAKO,    RESOURCE_ID_IMAGE_PURIN,   0x0055FF, 0x000000, 0xFFFF00, 0x55AAFF, 0x00AAFF, true},
};
#define NUM_SLOTS ((int)ARRAY_LENGTH(SLOTS))
#define NIGHT_SLOT (NUM_SLOTS - 1)

static const char *const DAYS[] = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"};
static const char *const MONTHS[] = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                                     "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};
static const char *const KANJI[] = {"日", "月", "火", "水", "木", "金", "土"};

static const GPoint STARS[] = {
  {150, 12}, {186, 30}, {96, 70}, {140, 66}, {22, 96}, {60, 110}, {8, 40},
  {176, 110}, {120, 128}, {30, 142}, {84, 150}, {190, 150}, {12, 188},
};

// Geometry
#define FOCUS_CENTRE GPoint(147, 172)
#define FOCUS_LINES 36
static const GPoint FOOD_ORIGIN = {0, 150};
static const GPoint HERO_ORIGIN = {90, 111};

static Window *s_window;
static Layer *s_canvas;
static GFont s_time_font, s_date_font, s_kanji_font;
static GBitmap *s_hero, *s_food;
static int s_slot = -1;
static char s_time[8], s_date[16];
static int s_wday;

static GBitmap *s_cache;     // see canvas_update
static bool s_cache_valid;

static GPoint s_panel_pts[4];
static GPath *s_panel;

static int slot_for_hour(int hour) {
  for (int i = NUM_SLOTS - 1; i >= 0; i--) {
    if (hour >= SLOTS[i].from_hour) return i;
  }
  return NIGHT_SLOT;  // the small hours belong to the night slot
}

static void set_slot(int slot) {
  if (slot == s_slot) return;
  s_slot = slot;
  s_cache_valid = false;
  if (s_hero) gbitmap_destroy(s_hero);
  if (s_food) gbitmap_destroy(s_food);
  s_hero = gbitmap_create_with_resource(SLOTS[slot].hero);
  s_food = gbitmap_create_with_resource(SLOTS[slot].food);
}

// ---------------------------------------------------------------- drawing

static GPoint polar(GPoint c, int32_t angle, int radius) {
  return GPoint(c.x + (int)(cos_lookup(angle) * radius / TRIG_MAX_RATIO),
                c.y + (int)(sin_lookup(angle) * radius / TRIG_MAX_RATIO));
}

// Manga focus lines: strokes of varying weight pointing at the hero.
static void draw_focus_lines(GContext *ctx, GColor colour) {
  uint32_t seed = 7;
  graphics_context_set_stroke_color(ctx, colour);
  for (int i = 0; i < FOCUS_LINES; i++) {
    seed = seed * 1103515245u + 12345u;
    int jitter = (seed >> 16) & 0xFF;
    int32_t angle = TRIG_MAX_ANGLE * i / FOCUS_LINES + (jitter - 128) * 3;
    graphics_context_set_stroke_width(ctx, 1 + jitter % 3);
    graphics_draw_line(ctx, polar(FOCUS_CENTRE, angle, 62 + jitter % 28),
                       polar(FOCUS_CENTRE, angle, 210));
  }
  graphics_context_set_stroke_width(ctx, 1);
}

static void draw_stars(GContext *ctx) {
  for (unsigned i = 0; i < ARRAY_LENGTH(STARS); i++) {
    GPoint p = STARS[i];
    if (i % 3 == 0) {
      graphics_context_set_stroke_color(ctx, GColorIcterine);
      graphics_draw_line(ctx, GPoint(p.x - 2, p.y), GPoint(p.x + 2, p.y));
      graphics_draw_line(ctx, GPoint(p.x, p.y - 2), GPoint(p.x, p.y + 2));
    } else {
      graphics_context_set_stroke_color(ctx, GColorWhite);
      graphics_draw_pixel(ctx, p);
    }
  }
}

static void draw_background(GContext *ctx, GRect bounds, const Slot *slot) {
  graphics_context_set_fill_color(ctx, GColorFromHEX(slot->bottom));
  graphics_fill_rect(ctx, bounds, 0, GCornerNone);
  draw_focus_lines(ctx, GColorFromHEX(slot->focus));

  // Upper panel, drawn over the focus lines so they stay in the lower half.
  graphics_context_set_fill_color(ctx, GColorFromHEX(slot->top));
  gpath_draw_filled(ctx, s_panel);

  // Speed streaks, parallel to the slash.
  static const int16_t STREAKS[][2] = {  // x, y
    {10, 94}, {60, 76}, {120, 52}, {150, 44}, {30, 120}, {96, 92},
  };
  static const int16_t LENGTHS[] = {70, 50, 80, 40, 40, 60};
  graphics_context_set_stroke_color(ctx, GColorFromHEX(slot->streak));
  graphics_context_set_stroke_width(ctx, 3);
  for (unsigned i = 0; i < ARRAY_LENGTH(LENGTHS); i++) {
    int x = STREAKS[i][0], y = STREAKS[i][1], len = LENGTHS[i];
    graphics_draw_line(ctx, GPoint(x, y), GPoint(x + len, y - len * 11 / 20));
  }
  graphics_context_set_stroke_width(ctx, 1);
  if (slot->stars) draw_stars(ctx);

  // The slash itself: a black bar with a coloured stripe under it.
  graphics_context_set_stroke_color(ctx, GColorBlack);
  graphics_context_set_stroke_width(ctx, 7);
  graphics_draw_line(ctx, GPoint(-6, 153), GPoint(206, 37));
  graphics_context_set_stroke_color(ctx, GColorFromHEX(slot->stripe));
  graphics_context_set_stroke_width(ctx, 5);
  graphics_draw_line(ctx, GPoint(-6, 161), GPoint(206, 45));
  graphics_context_set_stroke_width(ctx, 1);
}

static void draw_text(GContext *ctx, const char *text, GFont font, GRect box,
                      GTextAlignment align) {
  graphics_draw_text(ctx, text, font, box, GTextOverflowModeWordWrap, align, NULL);
}

// Text with a chunky outline and an optional hard drop shadow, comic style.
//
// Stamping the text dozens of times at offsets is slow, so the text is drawn once
// in a marker colour, read back from the frame buffer as a bitmask, and grown
// outwards with bit operations: a disc of the outline radius, then smeared down
// and right for the shadow. Text pixels become `fill`, the grown ring black.
#define MARKER GColorImperialPurple  // never used anywhere else on the face
#define MASK_WORDS 7                 // 32-bit words per row: 224 bits >= 200 px
#define MASK_ROWS 72                 // tallest text box plus outline and shadow

typedef uint32_t MaskRow[MASK_WORDS];
static MaskRow s_text[MASK_ROWS], s_spread[MASK_ROWS], s_ink[MASK_ROWS];

// acc |= row shifted by k pixels (k > 0 moves right), |k| < 32.
static void or_shifted(uint32_t *acc, const uint32_t *row, int k) {
  for (int w = 0; w < MASK_WORDS; w++) {
    if (k > 0) {
      acc[w] |= (row[w] << k) | (w > 0 ? row[w - 1] >> (32 - k) : 0);
    } else if (k < 0) {
      acc[w] |= (row[w] >> -k) | (w < MASK_WORDS - 1 ? row[w + 1] << (32 + k) : 0);
    } else {
      acc[w] |= row[w];
    }
  }
}

static void draw_outlined_text(GContext *ctx, const char *text, GFont font, GRect box,
                               GTextAlignment align, GColor fill, int outline, int shadow) {
  graphics_context_set_text_color(ctx, MARKER);
  graphics_draw_text(ctx, text, font, box, GTextOverflowModeWordWrap, align, NULL);

  GBitmap *fb = graphics_capture_frame_buffer(ctx);
  if (!fb) return;
  int top = box.origin.y;
  int rows = box.size.h + outline + shadow;
  int screen_h = gbitmap_get_bounds(fb).size.h;
  if (rows > MASK_ROWS) rows = MASK_ROWS;
  if (top + rows > screen_h) rows = screen_h - top;

  // Read the marker pixels into a bitmask.
  memset(s_text, 0, sizeof(MaskRow) * rows);
  for (int y = 0; y < rows; y++) {
    GBitmapDataRowInfo info = gbitmap_get_data_row_info(fb, top + y);
    for (int x = info.min_x; x <= info.max_x && x < MASK_WORDS * 32; x++) {
      if (info.data[x] == MARKER.argb) s_text[y][x >> 5] |= 1u << (x & 31);
    }
  }

  // Disc: each row spreads sideways by the half-width of the disc at that height,
  // matching the old ring test dx^2 + dy^2 <= outline^2 + 1.
  memset(s_spread, 0, sizeof(MaskRow) * rows);
  for (int dy = -outline; dy <= outline; dy++) {
    int half = 0;
    while ((half + 1) * (half + 1) + dy * dy <= outline * outline + 1) half++;
    for (int y = 0; y < rows; y++) {
      int src = y - dy;
      if (src < 0 || src >= rows) continue;
      for (int dx = -half; dx <= half; dx++) or_shifted(s_spread[y], s_text[src], dx);
    }
  }
  // Shadow: repeat the disc stepping down and right.
  memset(s_ink, 0, sizeof(MaskRow) * rows);
  for (int s = 0; s <= shadow; s++) {
    for (int y = s; y < rows; y++) or_shifted(s_ink[y], s_spread[y - s], s);
  }

  // Paint: text pixels get the fill colour, the rest of the grown shape black.
  for (int y = 0; y < rows; y++) {
    GBitmapDataRowInfo info = gbitmap_get_data_row_info(fb, top + y);
    for (int w = 0; w < MASK_WORDS; w++) {
      if (!s_ink[y][w]) continue;
      for (int b = 0; b < 32; b++) {
        int x = (w << 5) | b;
        if (x < info.min_x || x > info.max_x || !(s_ink[y][w] & (1u << b))) continue;
        info.data[x] = (s_text[y][w] & (1u << b)) ? fill.argb : GColorBlack.argb;
      }
    }
  }
  graphics_release_frame_buffer(ctx, fb);
}

// Weekday kanji in a red seal, like a hanko stamp.
static void draw_stamp(GContext *ctx, GPoint centre, const char *kanji, GColor ring) {
  graphics_context_set_fill_color(ctx, ring);
  graphics_fill_circle(ctx, centre, 16);
  graphics_context_set_fill_color(ctx, GColorRed);
  graphics_fill_circle(ctx, centre, 14);
  graphics_context_set_text_color(ctx, GColorWhite);
  draw_text(ctx, kanji, s_kanji_font, GRect(centre.x - 15, centre.y - 14, 30, 24),
            GTextAlignmentCenter);
}

static void draw_sprite(GContext *ctx, GBitmap *bitmap, GPoint origin) {
  if (!bitmap) return;
  GRect frame = gbitmap_get_bounds(bitmap);
  frame.origin = origin;
  graphics_draw_bitmap_in_rect(ctx, bitmap, frame);
}

// Everything but the time only changes with the slot or the day, so it is drawn
// once into s_cache and copied back each minute.

static void copy_frame(GBitmap *from, GBitmap *to) {
  int h = gbitmap_get_bounds(from).size.h;
  for (int y = 0; y < h; y++) {
    GBitmapDataRowInfo src = gbitmap_get_data_row_info(from, y);
    GBitmapDataRowInfo dst = gbitmap_get_data_row_info(to, y);
    memcpy(dst.data + src.min_x, src.data + src.min_x, src.max_x - src.min_x + 1);
  }
}

static void draw_static(GContext *ctx, GRect bounds) {
  const Slot *slot = &SLOTS[s_slot];
  draw_background(ctx, bounds, slot);

  graphics_context_set_compositing_mode(ctx, GCompOpSet);
  draw_sprite(ctx, s_hero, HERO_ORIGIN);
  draw_sprite(ctx, s_food, FOOD_ORIGIN);
  graphics_context_set_compositing_mode(ctx, GCompOpAssign);

  draw_outlined_text(ctx, s_date, s_date_font, GRect(11, 62, 160, 26),
                     GTextAlignmentLeft, GColorYellow, 2, 0);
  draw_stamp(ctx, GPoint(176, 82), KANJI[s_wday], GColorWhite);
}

// Build with PROFILE defined to log how long each redraw takes.
static void canvas_update(Layer *layer, GContext *ctx) {
#ifdef PROFILE
  time_t t0_s; uint16_t t0_ms = time_ms(&t0_s, NULL);
  bool full = !(s_cache && s_cache_valid);
#endif
  GRect bounds = layer_get_bounds(layer);

  if (s_cache && s_cache_valid) {
    GBitmap *fb = graphics_capture_frame_buffer(ctx);
    if (fb) {
      copy_frame(s_cache, fb);
      graphics_release_frame_buffer(ctx, fb);
    }
  } else {
    draw_static(ctx, bounds);
    GBitmap *fb = graphics_capture_frame_buffer(ctx);
    if (fb) {
      if (!s_cache) {
        s_cache = gbitmap_create_blank(gbitmap_get_bounds(fb).size, gbitmap_get_format(fb));
      }
      if (s_cache) {
        copy_frame(fb, s_cache);
        s_cache_valid = true;
      }
      graphics_release_frame_buffer(ctx, fb);
    }
  }

  draw_outlined_text(ctx, s_time, s_time_font, GRect(8, 0, 192, 60),
                     GTextAlignmentLeft, GColorWhite, 3, 3);
#ifdef PROFILE
  time_t t1_s; uint16_t t1_ms = time_ms(&t1_s, NULL);
  APP_LOG(APP_LOG_LEVEL_INFO, "redraw %d ms (%s)",
          (int)((t1_s - t0_s) * 1000 + t1_ms - t0_ms), full ? "full" : "cached");
#endif
}

// ---------------------------------------------------------------- time

static void update_time(struct tm *t) {
#ifdef DEMO_HOUR  // pin the clock, for taking screenshots of each time slot
  t->tm_hour = DEMO_HOUR;
  t->tm_min = 15;
#endif
  int hour = t->tm_hour;
  set_slot(slot_for_hour(hour));
  if (!clock_is_24h_style()) {
    hour = hour % 12 == 0 ? 12 : hour % 12;
  }
  snprintf(s_time, sizeof(s_time), "%d:%02d", hour, t->tm_min);
  char date[sizeof(s_date)];
  snprintf(date, sizeof(date), "%s %d %s", DAYS[t->tm_wday], t->tm_mday, MONTHS[t->tm_mon]);
  if (strcmp(date, s_date) != 0) {
    strcpy(s_date, date);
    s_cache_valid = false;
  }
  s_wday = t->tm_wday;
  if (s_canvas) layer_mark_dirty(s_canvas);
}

static void tick_handler(struct tm *tick_time, TimeUnits changed) {
  update_time(tick_time);
}

// ---------------------------------------------------------------- window

static void window_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  s_canvas = layer_create(layer_get_bounds(root));
  layer_set_update_proc(s_canvas, canvas_update);
  layer_add_child(root, s_canvas);
}

static void window_unload(Window *window) {
  layer_destroy(s_canvas);
  s_canvas = NULL;
}

static void init(void) {
  s_time_font = fonts_load_custom_font(resource_get_handle(RESOURCE_ID_FONT_TIME_48));
  s_date_font = fonts_load_custom_font(resource_get_handle(RESOURCE_ID_FONT_DATE_18));
  s_kanji_font = fonts_load_custom_font(resource_get_handle(RESOURCE_ID_FONT_KANJI_18));

  s_panel_pts[0] = GPoint(0, 0);
  s_panel_pts[1] = GPoint(200, 0);
  s_panel_pts[2] = GPoint(200, 41);
  s_panel_pts[3] = GPoint(0, 151);
  static const GPathInfo PANEL_INFO = {4, s_panel_pts};
  s_panel = gpath_create(&PANEL_INFO);

  time_t now = time(NULL);
  update_time(localtime(&now));

  s_window = window_create();
  window_set_window_handlers(s_window, (WindowHandlers){
    .load = window_load,
    .unload = window_unload,
  });
  window_stack_push(s_window, true);
#ifdef PROFILE  // redraw every second, to collect timings quickly
  tick_timer_service_subscribe(SECOND_UNIT, tick_handler);
#else
  tick_timer_service_subscribe(MINUTE_UNIT, tick_handler);
#endif
}

static void deinit(void) {
  tick_timer_service_unsubscribe();
  window_destroy(s_window);
  gpath_destroy(s_panel);
  if (s_hero) gbitmap_destroy(s_hero);
  if (s_food) gbitmap_destroy(s_food);
  if (s_cache) gbitmap_destroy(s_cache);
  fonts_unload_custom_font(s_time_font);
  fonts_unload_custom_font(s_date_font);
  fonts_unload_custom_font(s_kanji_font);
}

int main(void) {
  init();
  app_event_loop();
  deinit();
}
