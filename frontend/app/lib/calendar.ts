import dayjs from "dayjs";
import "dayjs/locale/en-gb"; // weeks start on Monday
import { dayjsLocalizer } from "react-big-calendar";
import type { Event } from "react-big-calendar";
import ColorHashModule from "color-hash";

dayjs.locale("en-gb");

export const localizer = dayjsLocalizer(dayjs);

type ColorHashCtor = new (options: {
    lightness: number[];
    saturation: number[];
}) => { hex(input: string): string };

// color-hash@2 wraps its class in `.default` when loaded as CJS, and the
// interop shape differs between Vite dev SSR and the production bundle.
const ColorHash = ((ColorHashModule as unknown as { default?: ColorHashCtor }).default ??
    (ColorHashModule as unknown as ColorHashCtor)) as ColorHashCtor;

const colorHash = new ColorHash({ lightness: [0.6, 0.7, 0.8], saturation: [0.4, 0.5, 0.6] });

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

export type TimetableCalendarEvent = Event & { resource: TimetableEventResource };

export function parseCalendarEvents(data: TimetableEventResource[]): TimetableCalendarEvent[] {
    return data.map((event) => ({
        title: event.extras?.summary ?? "",
        start: event.start ? new Date(event.start) : new Date(),
        end: event.end ? new Date(event.end) : new Date(),
        allDay: false,
        resource: event,
    }));
}

export function formatWeeks(weeks: number[]): string {
    if (weeks.length === 0) return "";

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