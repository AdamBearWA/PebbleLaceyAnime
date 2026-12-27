# Lacey Anime

A watchface for the Pebble Time 2 (`emery`, 200x228, 64 colours): a manga-panel
background with the time, the date and a kanji weekday stamp, and a chibi hero
and a snack that change through the day.

![The watchface at five times of day](screenshots/all-day.png)

## Through the day

The lower panel stays black so the characters stand out; the top panel, the
accent lines, the hero and the snack change with the time slot. The slots are packed
into waking hours (about 07:00 to 20:00) so all five are seen each day.

| Time | Hero | Snack | Top panel | Screenshot |
|---|---|---|---|---|
| 05:00 - 10:00 | Bakugo | Onigiri | Gold | ![Morning](screenshots/morning-onigiri.png) |
| 10:00 - 13:00 | Kirishima | Ramen | Orange | ![Lunch](screenshots/lunch-ramen.png) |
| 13:00 - 16:00 | Shoto | Dango | Hot pink | ![Afternoon](screenshots/afternoon-dango.png) |
| 16:00 - 18:00 | Deku | Sushi | Red | ![Evening](screenshots/evening-sushi.png) |
| 18:00 - 05:00 | Ochako | Pudding | Blue, with stars | ![Night](screenshots/night-pudding.png) |

The time follows the watch's 12h/24h setting. The red stamp shows the weekday in
kanji (日 月 火 水 木 金 土, Sunday to Saturday).

The screenshots were taken on the watch with `pebble screenshot`, which shows
colours roughly as the reflective display renders them, so they look softer than
the same colours on a backlit monitor.

## Build and install

Requires the Pebble SDK (the `pebble` command-line tool).

```sh
pebble build
pebble install --emulator emery        # run in the emulator
pebble install --phone <phone-ip>      # install on a watch via the developer connection
```

To capture a particular time slot, add `#define DEMO_HOUR 12` (any hour) to the
top of `src/c/main.c` before building; it pins the clock to that hour.

## Layout of the project

- `src/c/main.c` - the watchface: drawing, colour schemes per time slot, clock.
- `tools/make_art.py` - draws every sprite with Pillow and writes
  `resources/images/*.png`. Run `python3 tools/make_art.py` after editing it.
- `resources/fonts/` - a subset of Mochiy Pop One (digits, capitals and the
  weekday kanji).

## Credits

- Font: [Mochiy Pop One](https://fonts.google.com/specimen/Mochiy+Pop+One),
  SIL Open Font License (see `resources/fonts/MochiyPopOne-OFL.txt`).
- Katsuki Bakugo is a character from *My Hero Academia* by Kohei Horikoshi. The
  sprite here is unofficial fan art for a personal, non-commercial watchface and
  is not affiliated with or endorsed by the rights holders.
