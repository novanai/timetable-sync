/**
 * Calendar helpers: parsing API payloads into `@mantine/schedule` events,
 * week formatting and per-course event colours.
 */
import type { ScheduleEventData } from "@mantine/schedule";
import dayjs from "dayjs";
import "dayjs/locale/en-gb"; // weeks start on Monday
import ColorHashModule from "color-hash";

dayjs.locale("en-gb");

/** Datetime format used by `@mantine/schedule` event start/end values. */
const EVENT_TIME_FORMAT = "YYYY-MM-DD HH:mm:ss";

type ColorHashCtor = new (options: {
    lightness: number[];
    saturation: number[];
}) => { hex(input: string): string };

// color-hash@2 wraps its class in `.default` when loaded as CJS, and the
// interop shape differs between Vite dev SSR and the production bundle —
// unwrap defensively so both work.
const ColorHash = ((ColorHashModule as unknown as { default?: ColorHashCtor }).default ??
    (ColorHashModule as unknown as ColorHashCtor)) as ColorHashCtor;

const colorHash = new ColorHash({ lightness: [0.6, 0.7, 0.8], saturation: [0.4, 0.5, 0.6] });

/** Stable colour for a course event, based on its first word (e.g. "CC123 ..."). */
export function eventColor(title: string): string {
    return colorHash.hex(title.split(" ")[0]);
}

type TimetableEventResource = {
    extras?: { summary?: string; description?: string; location?: string; location_long?: string };
    start?: string;
    end?: string;
    staff_member?: string;
    weeks?: number[];
};

/** A schedule event carrying the raw API payload in `payload.resource`. */
export type TimetableScheduleEvent = ScheduleEventData<{ resource: TimetableEventResource }>;

export function parseScheduleEvents(data: TimetableEventResource[]): TimetableScheduleEvent[] {
    return data.map((resource, index) => {
        const start = resource.start ? dayjs(resource.start) : dayjs();
        // The API sometimes omits the end time; assume an hour-long event.
        const end = resource.end ? dayjs(resource.end) : start.add(1, "hour");

        return {
            id: index,
            title: resource.extras?.summary ?? "",
            start: start.format(EVENT_TIME_FORMAT),
            end: end.format(EVENT_TIME_FORMAT),
            color: eventColor(resource.extras?.summary ?? ""),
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
