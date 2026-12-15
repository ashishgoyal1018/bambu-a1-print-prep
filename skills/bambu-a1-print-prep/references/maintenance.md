# Maintenance for the A1 and A1 mini

Bambu mostly gives condition-based advice ("replace when worn") rather than fixed hours. The intervals below are a
practical schedule for a printer that runs many hours a day; for light hobby use, stretch them. Always prefer the
current pages of the [Bambu Lab wiki](https://wiki.bambulab.com/en/a1-mini/maintenance) when they differ.

## Build plate (Textured PEI)

- **Clean it with warm water and dish soap**, not alcohol, as the default. Bambu recommends detergent for the textured
  plate because alcohol can spread finger oils across the texture instead of removing them
  ([Bambu wiki: PEI plate cleaning](https://wiki.bambulab.com/en/filament-acc/acc/pei-plate-clean-guide)).
- **How:** let the plate cool; take it off; a few drops of liquid dish soap on the soft side of a sponge; rinse with
  warm (not boiling) water; dry with paper towel or a lint-free cloth. From then on hold it **only by the edges**.
- **When:** about weekly with daily use; before any long print (8 h+); whenever prints start coming loose; after you
  touched the surface; after a failed print.
- Isopropyl alcohol is fine as a quick wipe between washes, not instead of them.
- **Never** use acetone or other ketones (they damage PEI), steel wool or scouring pads.
- PLA on Textured PEI needs no glue stick.
- Replace the plate when shiny, smooth patches appear where prints no longer stick.

## Calibration

The printer levels the bed automatically before each print (if enabled). Run **Full calibration** from the printer's
screen:
- after **moving the printer** to a new place or table (vibration behaviour changes with the surface);
- after changing the hotend or nozzle;
- after a firmware update;
- when quality suddenly drops (wavy walls, bad first layer);
- otherwise about once a month with heavy use.

**Flow dynamics calibration:** tick it in the print dialog the first time you use a **new filament brand or a new
spool**, especially for budget filament, which varies more from spool to spool.

## Schedule

| When | What |
|---|---|
| Every print | The plate has no leftover plastic; the nozzle wiper is clean; the filament isn't tangled. |
| Weekly | Wash the plate. Empty the purge waste. Wipe dust off the rails with a dry cloth. |
| Every 2–4 weeks with heavy use | Lubricate the X and Y rails and the Z lead screw. Bambu's wiki uses [WD-40 Multi-Use Product](https://wiki.bambulab.com/en/a1-mini/maintenance/lubricate-y-axis-with-wd-40-multi-use-product) for the A1 mini and warns against untested lubricants. Follow the videos on the [period maintenance page](https://wiki.bambulab.com/en/a1-mini/maintenance/period-maintenance). |
| About every 5 spools of PLA/PETG | Clean the hotend (Bambu's period maintenance guidance). |
| Monthly | Run the belt / vibration check from the printer ([belt tension](https://wiki.bambulab.com/en/A1-mini/maintenance/belt_tension)). Check for loose screws. |
| When worn | Nozzle wiper when [cracked or deformed](https://wiki.bambulab.com/en/a1-mini/maintenance/nozle-wiper-replacement); PTFE tube (A1 mini: 4 mm outside, 2.5 mm inside) when scratched or worn; filament cutter when it no longer cuts cleanly. |

**Filament storage:** keep open spools in an airtight box with silica gel. Stringing, popping or crackling sounds, and
weak layers mean the filament is wet: dry it before long prints.

## Nozzle and hotend

- **Stock:** 0.4 mm **stainless steel** nozzle. On the A1 series the nozzle is part of a quick-swap hotend; you replace
  the whole hotend ([Bambu wiki: hotend replacement](https://wiki.bambulab.com/en/a1-mini/maintenance/hotend-heating-assembly-replacement)).
- **How long it lasts:** there is no fixed hour count. Plain PLA, PETG and TPU wear it very slowly (hundreds to over a
  thousand hours). **Abrasive filaments** (glow-in-the-dark, carbon fibre, wood-fill, marble/stone) wear stainless
  quickly: use a **hardened steel** hotend for those.
- **What damages it:** abrasive filament; a "blob" when a loose print wraps plastic around the hotend (the A1 series
  [detects this and stops](https://wiki.bambulab.com/en/a1-mini/manual/nozzle-warp-detection); clean it while warm);
  crashes into curled-up prints; scraping a hot nozzle with metal tools.
- **Signs it needs replacing:** blobby surfaces or lost detail; under-extrusion that stays after cleaning; clogs that
  keep coming back; auto-calibration failing; parts coming out the wrong size.
- **Clogs:** use the printer's built-in cold-pull function and repeat until the pulled filament tip comes out clean
  ([Bambu wiki: which part is clogged](https://wiki.bambulab.com/en/a1-mini/troubleshooting/how-to-check-which-part-is-clogged)).
  The thin needle supplied with the printer can clear the tip when the nozzle is hot.

## Spare parts worth keeping

- One spare **0.4 mm hotend**, ideally hardened steel (it also handles abrasive filament). A failed hotend then costs
  five minutes, not a week of waiting.
- A nozzle wiper and a short length of PTFE tube.
- A spare textured PEI plate if you print every day.

Buy genuine parts from the [Bambu Lab store](https://store.bambulab.com) or an authorised reseller in your country.
Very cheap "compatible" hotends often fit or seal poorly.
