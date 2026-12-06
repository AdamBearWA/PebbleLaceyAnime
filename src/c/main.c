#include <pebble.h>

// Lacey Anime: a Pebble Time 2 (emery, 200x228) watchface.
// A diagonal "manga panel" background, a chibi hero, and a snack that
// changes with the time of day along with the colour scheme.

typedef struct {
  uint8_t from_hour;      // slot starts at this hour (inclusive)
  uint32_t food;          // resource id of the snack
  uint32_t top, bottom;   // panel colours (hex)
  uint32_t stripe, streak, focus;
  bool stars;
} Slot;

// Slots are packed into waking hours (roughly 07:00 to 20:00) so all five get seen.
// The lower panel stays black all day so the sprites (which carry a white
// sticker border) never blend into it; the top panel and line colours change.
static const Slot SLOTS[] = {
  {5,  RESOURCE_ID_IMAGE_ONIGIRI, 0xFFAA00, 0x000000, 0xFF0000, 0xFFFF55, 0xFFFF00, false},
  {10, RESOURCE_ID_IMAGE_RAMEN,   0xFF5500, 0x000000, 0xFFFF00, 0xFFAA00, 0xFFAA00, false},
  {13, RESOURCE_ID_IMAGE_DANGO,   0xFF0055, 0x000000, 0x00FFFF, 0xFF55AA, 0x00FFFF, false},
  {16, RESOURCE_ID_IMAGE_SUSHI,   0xFF0000, 0x000000, 0xFFFFFF, 0xFF5555, 0xFF0000, false},
  {18, RESOURCE_ID_IMAGE_PURIN,   0x0055FF, 0x000000, 0xFFFF00, 0x55AAFF, 0x00AAFF, true},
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
  if (s_food) gbitmap_destroy(s_food);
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
                      GTextAlignment align, int dx, int dy) {
  box.origin.x += dx;
  box.origin.y += dy;
  graphics_draw_text(ctx, text, font, box, GTextOverflowModeWordWrap, align, NULL);
}

// Text with a chunky outline and an optional hard drop shadow, comic style.
static void draw_outlined_text(GContext *ctx, const char *text, GFont font, GRect box,
                               GTextAlignment align, GColor fill, int outline, int shadow) {
  graphics_context_set_text_color(ctx, GColorBlack);
  for (int s = 0; s <= shadow; s++) {
    for (int dx = -outline; dx <= outline; dx++) {
      for (int dy = -outline; dy <= outline; dy++) {
        bool on_ring = dx * dx + dy * dy <= outline * outline + 1 &&
                       (abs(dx) == outline || abs(dy) == outline ||
                        dx * dx + dy * dy >= (outline - 1) * (outline - 1) + 1);
        // only the trailing edge of the shadow needs the full ring
        if (on_ring && (s == 0 || s == shadow || (dx >= 0 && dy >= 0))) {
          draw_text(ctx, text, font, box, align, dx + s, dy + s);
        }
      }
    }
  }
  graphics_context_set_text_color(ctx, fill);
  draw_text(ctx, text, font, box, align, 0, 0);
}

// Weekday kanji in a red seal, like a hanko stamp.
static void draw_stamp(GContext *ctx, GPoint centre, const char *kanji, GColor ring) {
  graphics_context_set_fill_color(ctx, ring);
  graphics_fill_circle(ctx, centre, 16);
  graphics_context_set_fill_color(ctx, GColorRed);
  graphics_fill_circle(ctx, centre, 14);
  graphics_context_set_text_color(ctx, GColorWhite);
  draw_text(ctx, kanji, s_kanji_font, GRect(centre.x - 15, centre.y - 14, 30, 24),
            GTextAlignmentCenter, 0, 0);
}

static void draw_sprite(GContext *ctx, GBitmap *bitmap, GPoint origin) {
  if (!bitmap) return;
  GRect frame = gbitmap_get_bounds(bitmap);
  frame.origin = origin;
  graphics_draw_bitmap_in_rect(ctx, bitmap, frame);
}

static void canvas_update(Layer *layer, GContext *ctx) {
  GRect bounds = layer_get_bounds(layer);
  const Slot *slot = &SLOTS[s_slot];

  draw_background(ctx, bounds, slot);

  graphics_context_set_compositing_mode(ctx, GCompOpSet);
  draw_sprite(ctx, s_hero, HERO_ORIGIN);
  draw_sprite(ctx, s_food, FOOD_ORIGIN);

  draw_outlined_text(ctx, s_time, s_time_font, GRect(8, 0, 192, 60),
                     GTextAlignmentLeft, GColorWhite, 3, 3);
  draw_outlined_text(ctx, s_date, s_date_font, GRect(11, 62, 160, 26),
                     GTextAlignmentLeft, GColorYellow, 2, 0);
  draw_stamp(ctx, GPoint(176, 82), KANJI[s_wday], GColorWhite);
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
  snprintf(s_date, sizeof(s_date), "%s %d %s", DAYS[t->tm_wday], t->tm_mday, MONTHS[t->tm_mon]);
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
  s_hero = gbitmap_create_with_resource(RESOURCE_ID_IMAGE_BAKUGO);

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
  tick_timer_service_subscribe(MINUTE_UNIT, tick_handler);
}

static void deinit(void) {
  tick_timer_service_unsubscribe();
  window_destroy(s_window);
  gpath_destroy(s_panel);
  gbitmap_destroy(s_hero);
  if (s_food) gbitmap_destroy(s_food);
  fonts_unload_custom_font(s_time_font);
  fonts_unload_custom_font(s_date_font);
  fonts_unload_custom_font(s_kanji_font);
}

int main(void) {
  init();
  app_event_loop();
  deinit();
}
