/**
 * Calendar helpers: parsing API payloads into `@mantine/schedule` events,
 * week formatting and per-course event colours.
 */
import type { MantineColor } from "@mantine/core";
import type { ScheduleEventData } from "@mantine/schedule";
import ColorHashModule from "color-hash";
import dayjs from "dayjs";
import "dayjs/locale/en-gb"; // weeks start on Monday
import type { TimetableEventResource } from "~/lib/api";
import { TIMETABLE_EVENT_VARIANT } from "~/lib/themes";

dayjs.locale("en-gb");

/** Datetime format used by `@mantine/schedule` event start/end values. */
const EVENT_TIME_FORMAT = "YYYY-MM-DD HH:mm:ss";

/** Trailing " (Group X)" marker that grouped-tutorial summaries carry; the
 *  letter is also reported as the event's top-level `group_name`. */
const GROUP_SUFFIX_RE = /\s*\(Group\s+[A-Z0-9]+\)\s*$/i;

type ColorHashCtor = new (options: {
    lightness: number[];
    saturation: number[];
}) => { hsl(input: string): [number, number, number] };

// color-hash@2 wraps its class in `.default` when loaded as CJS, and the
// interop shape differs between Vite dev SSR and the production bundle —
// unwrap defensively so both work.
const ColorHash = ((ColorHashModule as unknown as { default?: ColorHashCtor }).default ??
    (ColorHashModule as unknown as ColorHashCtor)) as ColorHashCtor;

// Single lightness/saturation values: only the hashed hue is of interest —
// it decides which palette colour an event gets.
const colorHash = new ColorHash({ lightness: [0.5], saturation: [0.8] });

/**
 * Palette of Mantine theme colours used for events, ordered by hue so the
 * hashed hue roughly matches the colour's own hue. Using theme colour names
 * (rather than arbitrary hex) means Mantine's variant colour resolver
 * produces readable background/text combinations in both light and dark mode.
 */
const EVENT_COLORS: readonly MantineColor[] = [
    "orange",
    "yellow",
    "lime",
    "green",
    "teal",
    "cyan",
    "blue",
    "violet",
    "grape",
    "red",
];

/** Stable palette colour for a course, based on its first word (e.g. "CC123 ..."). */
export function eventColor(title: string): MantineColor {
    const [hue] = colorHash.hsl(title.split(" ")[0]);
    const index = Math.floor((hue / 360) * EVENT_COLORS.length);
    return EVENT_COLORS[Math.min(index, EVENT_COLORS.length - 1)];
}

/** The activity-type letter of an event (`P`, `L`, `T`, `W`, `S`, `E`), or `null`
 *  when the event name could not be parsed into segments. Mirrors
 *  `timetable.models.ActivityType` in the backend's `timetable` package. */
export function activityTypeOf(event: TimetableScheduleEvent): string | null {
    return event.payload?.resource.extras?.event_name_data?.[0]?.activity_type ?? null;
}

/** A schedule event carrying the raw API payload in `payload.resource`. */
export type TimetableScheduleEvent = ScheduleEventData<{ resource: TimetableEventResource }>;

export function parseScheduleEvents(data: TimetableEventResource[]): TimetableScheduleEvent[] {
    return data.map((resource, index) => {
        const start = resource.start ? dayjs(resource.start) : dayjs();
        // The API sometimes omits the end time; assume an hour-long event.
        const end = resource.end ? dayjs(resource.end) : start.add(1, "hour");
        // Grouped tutorials append " (Group X)" to their summary; the letter is
        // reported as the top-level `group_name` and gets its own modal row, so
        // keep it out of the title (it would eat one of the two clamp lines).
        const summary = resource.group_name
            ? (resource.extras?.summary ?? "").replace(GROUP_SUFFIX_RE, "")
            : (resource.extras?.summary ?? "");

        return {
            id: index,
            title: summary,
            start: start.format(EVENT_TIME_FORMAT),
            end: end.format(EVENT_TIME_FORMAT),
            color: eventColor(summary),
            // Custom variant resolved by `timetableVariantColorsResolver`
            // (see themes.ts); the library only types it as 'filled' | 'light'.
            variant: TIMETABLE_EVENT_VARIANT as unknown as TimetableScheduleEvent["variant"],
            payload: { resource },
        };
    });
}

/** Compress a list of week numbers into range strings, e.g. [1,2,3,5] → "1-3, 5". */
export function formatWeeks(weeks: number[]): string {
    if (weeks.length === 0) {
        return "";
    }

    const ranges: string[] = [];

    let start = weeks[0];
    let end = weeks[0];

    for (let i = 1; i < weeks.length; i++) {
        const current = weeks[i];

        if (current === end + 1) {
            end = current;
        } else {
            ranges.push(start === end ? `${start}` : `${start}-${end}`);
            start = end = current;
        }
    }

    ranges.push(start === end ? `${start}` : `${start}-${end}`);

    return ranges.join(", ");
}
