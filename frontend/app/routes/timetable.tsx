import type { Route } from "./+types/timetable";
import { Button, Container, Divider, Group, Loader, Modal, Stack, Text } from "@mantine/core";
import { useLocalStorage, useMediaQuery } from "@mantine/hooks";
import { DayView, WeekView, type ScheduleEventData, type ScheduleViewLevel } from "@mantine/schedule";
import {
    IconCalendarWeek,
    IconClock,
    IconFileText,
    IconFlask,
    IconMapPin,
    IconMessageCircle,
    IconPencil,
    IconPresentation,
    IconTools,
    IconUser,
    IconUsersGroup,
    IconX,
} from "@tabler/icons-react";
import dayjs from "dayjs";
import { useCallback, useEffect, useMemo, useState, type CSSProperties } from "react";
import { useSearchParams } from "react-router";
import SearchSelect from "~/components/SearchSelect";
import {
    emptySelections,
    fetchCalendarEvents,
    fetchCategoryItemLabel,
    searchCategoryItems,
    TIMETABLE_CATEGORIES,
    type CategoryId,
    type Option,
    type Selections,
} from "~/lib/api";
import {
    activityTypeOf,
    formatWeeks,
    parseScheduleEvents,
    type TimetableScheduleEvent,
} from "~/lib/calendar";

/** Per-activity-type icon and label, keyed by the raw enum letter from
 *  `timetable.models.ActivityType` (P/L/T/W/S/E). */
const ACTIVITY_TYPE_META: Record<string, { icon: typeof IconX; label: string }> = {
    P: { icon: IconFlask, label: "Practical" },
    L: { icon: IconPresentation, label: "Lecture" },
    T: { icon: IconUsersGroup, label: "Tutorial" },
    W: { icon: IconTools, label: "Workshop" },
    S: { icon: IconMessageCircle, label: "Seminar" },
    E: { icon: IconPencil, label: "Examination" },
};

/** Style for the dimmed metadata lines (time range, location) inside an event block. */
const DIMMED_EVENT_LINE_STYLE: CSSProperties = {
    display: "block",
    fontSize: "0.6875rem",
    lineHeight: 1,
    opacity: 0.7,
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
    flexShrink: 0,
};

// Geometry constants for computing how many title lines fit in an event block.
// An event block's height is its duration × the view's slot height; the library
// gives the root 1px of padding per side, and the inner element 3px of vertical
// padding, setting a 0.75rem (12px) font. Overflow clips at the inner element's
// padding box, i.e. the slot height minus 2px. The title gets an explicit 16px
// line height (1.33em) so descenders (p, q, y) fit their line boxes even with
// fallback fonts, and both title and meta lines are flex-shrink: 0 so the
// browser can't squeeze them. The line budget math matches this layout.
const WEEK_SLOT_HEIGHT_PX = 60; // passed as WeekView's `slotHeight`
const DAY_SLOT_HEIGHT_PX = 64; // DayView's default 1-hour slot height
const EVENT_FONT_PX = 12;
const TITLE_LINE_HEIGHT_PX = 16;
const META_LINE_HEIGHT_PX = 11; // DIMMED_EVENT_LINE_STYLE: 0.6875rem × line-height 1
const EVENT_CLIP_ALLOWANCE_PX = 2; // the root's 1px padding per side

/** How many whole title lines fit above the two pinned metadata lines (time and
 *  location) in an event block of the given duration. At least 1, so a very
 *  short event still shows the title. */
function titleLineBudget(durationMinutes: number, slotHeightPx: number): number {
    const clipPx = (durationMinutes / 60) * slotHeightPx - EVENT_CLIP_ALLOWANCE_PX;
    return Math.max(1, Math.floor((clipPx - 2 * META_LINE_HEIGHT_PX) / TITLE_LINE_HEIGHT_PX));
}

export function meta(_args: Route.MetaArgs) {
    return [
        { title: "Timetable Viewer | TimetableSync" },
        { name: "description", content: "View your timetable." },
    ];
}

export default function Timetable() {
    const [searchParams, setSearchParams] = useSearchParams();

    // Seed selections from the URL so deep links render without a flash.
    const [selections, setSelections] = useState<Selections>(() => {
        const initial = emptySelections();
        for (const { id } of TIMETABLE_CATEGORIES) {
            initial[id] = searchParams.getAll(id).map((value) => ({ label: value, value }));
        }
        return initial;
    });

    const [events, setEvents] = useState<TimetableScheduleEvent[]>([]);
    const [selectedEvent, setSelectedEvent] = useState<TimetableScheduleEvent | null>(null);
    const [loadingEvents, setLoadingEvents] = useState(false);
    const [eventsFailed, setEventsFailed] = useState(false);
    // The date currently shown by the schedule views, as `YYYY-MM-DD`, seeded
    // from the URL (`?date=...`) so reloads and shared links restore it.
    const [date, setDate] = useState(() => {
        const param = searchParams.get("date");
        const parsed = param ? dayjs(param) : null;
        return parsed?.isValid() ? parsed.format("YYYY-MM-DD") : dayjs().format("YYYY-MM-DD");
    });
    // View level chosen via the day/week buttons in the view header; persisted
    // so the choice survives reloads. `null` means "follow the screen size"
    // (day on mobile, week otherwise).
    const [viewLevel, setViewLevel] = useLocalStorage<ScheduleViewLevel | null>({
        key: "schedule-view",
        defaultValue: null,
    });

    // Show a single day on small screens and a full week on larger ones.
    const isMobile = useMediaQuery("(max-width: 48em)");

    // Resolve display names for deep-linked selections (labels start as raw ids).
    useEffect(() => {
        for (const { id } of TIMETABLE_CATEGORIES) {
            const ids = searchParams.getAll(id);
            if (ids.length === 0) continue;

            Promise.all(ids.map((value) => fetchCategoryItemLabel(id, value))).then((options) => {
                setSelections((prev) => ({ ...prev, [id]: options }));
            });
        }
        // Only on mount: the URL is the source of truth at this point.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    // Keep the URL in sync with the selections and the viewed date…
    useEffect(() => {
        setSearchParams(
            (prev) => {
                const next = new URLSearchParams(prev);
                for (const { id } of TIMETABLE_CATEGORIES) {
                    next.delete(id);
                    for (const { value } of selections[id]) {
                        next.append(id, value);
                    }
                }
                next.set("date", date);
                return next;
            },
            // `preventScrollReset` stops <ScrollRestoration /> from jumping the
            // window to the top on every URL update (e.g. changing the week).
            { replace: true, preventScrollReset: true }
        );
    }, [selections, date, setSearchParams]);

    // …and fetch events whenever the selections change.
    useEffect(() => {
        const hasSelections = TIMETABLE_CATEGORIES.some(({ id }) => selections[id].length > 0);
        if (!hasSelections) {
            setEvents([]);
            setEventsFailed(false);
            setLoadingEvents(false);
            return;
        }

        let cancelled = false;
        setLoadingEvents(true);
        setEventsFailed(false);
        fetchCalendarEvents(selections)
            .then((data) => {
                if (cancelled) return;
                setEvents(parseScheduleEvents(data));
                setLoadingEvents(false);
            })
            .catch((err) => {
                console.error("Failed to load timetable events", err);
                if (!cancelled) {
                    setEvents([]);
                    setEventsFailed(true);
                    setLoadingEvents(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [selections]);

    const updateSelection = useCallback(
        (id: CategoryId) => (options: readonly Option[]) =>
            setSelections((prev) => ({ ...prev, [id]: options })),
        []
    );

    // Stable per-category option loaders (SearchSelect re-fetches whenever its
    // loadOptions reference changes, so these are memoised once).
    const loadOptions = useMemo(() => {
        const loaders = {} as Record<CategoryId, (query: string) => Promise<Option[]>>;
        for (const { id } of TIMETABLE_CATEGORIES) {
            loaders[id] = (query) => searchCategoryItems(id, query);
        }
        return loaders;
    }, []);

    // The schedule views hand back their generic event type; ours just carries
    // the raw API payload, so cast once at the boundary.
    const handleEventClick = (event: ScheduleEventData) =>
        setSelectedEvent(event as TimetableScheduleEvent);

    // Body rendered inside each calendar event block: the title, then time and
    // location lines pinned to the bottom of the block (flex column, full
    // height). The title wraps into as many lines as the block can fit above
    // the metadata — line-clamped to a whole-line budget derived from the
    // event's duration, so 1-hour events show ~2 lines and 2-hour events can
    // show the full title. `isWeek` also picks the location field: the short
    // room code in the narrow week-view columns vs. the full name in day view.
    // The block's background is a light tint of the event hue, whose matching
    // "light-color" text can be too close to it in light mode — so use the
    // theme's plain text colour instead.
    const renderEventBody = useCallback(
        (isWeek: boolean) =>
            (event: ScheduleEventData) => {
                const timetableEvent = event as TimetableScheduleEvent;
                const extras = timetableEvent.payload?.resource.extras;
                const activity = activityTypeOf(timetableEvent);
                const activityMeta = activity ? ACTIVITY_TYPE_META[activity] : undefined;
                const location = isWeek ? extras?.location : extras?.location_long;
                const start = dayjs(event.start);
                const timeRange = `${start.format("HH:mm")}-${dayjs(event.end).format("HH:mm")}`;
                const slotHeightPx = isWeek ? WEEK_SLOT_HEIGHT_PX : DAY_SLOT_HEIGHT_PX;
                const titleLines = titleLineBudget(dayjs(event.end).diff(start, "minute"), slotHeightPx);

                return (
                    <span
                        style={{
                            display: "flex",
                            flexDirection: "column",
                            height: "100%",
                            color: "var(--mantine-color-text)",
                        }}
                    >
                        <span
                            style={{
                                display: "-webkit-box",
                                WebkitLineClamp: titleLines,
                                WebkitBoxOrient: "vertical",
                                overflow: "hidden",
                                whiteSpace: "normal",
                                wordBreak: "break-word",
                                lineHeight: TITLE_LINE_HEIGHT_PX / EVENT_FONT_PX,
                                flexShrink: 0,
                            }}
                        >
                            {activityMeta && (
                                <activityMeta.icon
                                    size={11}
                                    style={{ verticalAlign: "-1px", marginRight: 2 }}
                                />
                            )}
                            {event.title}
                        </span>
                        <span style={DIMMED_EVENT_LINE_STYLE}>{timeRange}</span>
                        {location && <span style={DIMMED_EVENT_LINE_STYLE}>{location}</span>}
                    </span>
                );
            },
        []
    );

    // The view level to render: the user's choice if they clicked one of the
    // day/week/month/year buttons, otherwise day on mobile and week otherwise.
    const view = viewLevel ?? (isMobile ? "day" : "week");

    // Props shared by every schedule view.
    const viewProps = {
        date,
        onDateChange: setDate,
        events,
        onViewChange: setViewLevel,
    };

    // Only offer day and week views; month/year are not useful for a timetable.
    const viewSelectProps = { views: ["day", "week"] as const satisfies readonly ScheduleViewLevel[] };

    const scheduleView =
        view === "day" ? (
            <DayView
                {...viewProps}
                viewSelectProps={viewSelectProps}
                startTime="08:00:00"
                endTime="19:00:00"
                startScrollTime="08:00:00"
                withAllDaySlot={false}
                slotHeight={DAY_SLOT_HEIGHT_PX}
                onEventClick={handleEventClick}
                renderEventBody={renderEventBody(false)}
            />
        ) : (
            <WeekView
                {...viewProps}
                viewSelectProps={viewSelectProps}
                startTime="08:00:00"
                endTime="19:00:00"
                startScrollTime="08:00:00"
                withAllDaySlots={false}
                highlightToday
                slotHeight={WEEK_SLOT_HEIGHT_PX}
                onEventClick={handleEventClick}
                renderEventBody={renderEventBody(true)}
            />
        );

    const hasSelections = TIMETABLE_CATEGORIES.some(({ id }) => selections[id].length > 0);

    // The selected event's palette colour, used to tint the modal like its
    // calendar block (colour bar + header wash via CSS variables).
    const eventColorName = selectedEvent?.color;
    const colorVar = (shade: "filled" | "light") =>
        eventColorName ? `var(--mantine-color-${eventColorName}-${shade})` : undefined;

    // Activity-type icon/label for the modal's Type row, if the event name parsed.
    const selectedActivityMeta = selectedEvent
        ? ACTIVITY_TYPE_META[activityTypeOf(selectedEvent) ?? ""]
        : undefined;

    return (
        <Container size="md">
            <Stack gap="md" mb="md">
                {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                    <SearchSelect
                        key={id}
                        name={`select-${id}`}
                        label={label}
                        placeholder={`Choose ${id}s...`}
                        searchNoun={id}
                        loadOptions={loadOptions[id]}
                        value={selections[id]}
                        onChange={updateSelection(id)}
                        closeOnSelect
                    />
                ))}
                {hasSelections && (
                    <Group gap="sm" wrap="nowrap">
                        <Button
                            variant="subtle"
                            color="red"
                            size="compact-sm"
                            leftSection={<IconX size={14} />}
                            onClick={() => setSelections(emptySelections)}
                        >
                            Clear all
                        </Button>
                        {loadingEvents && (
                            <>
                                <Loader size="xs" />
                                <Text size="sm" c="dimmed">
                                    Loading timetable…
                                </Text>
                            </>
                        )}
                    </Group>
                )}
            </Stack>

            {eventsFailed && (
                <Text c="red" mb="md">
                    Failed to load your timetable — try again.
                </Text>
            )}
            {!hasSelections && !loadingEvents && (
                <Text c="dimmed" mb="md">
                    Select a course, module, or location above to see your timetable.
                </Text>
            )}

            <div style={{ marginTop: "1rem" }}>{scheduleView}</div>

            <Modal
                opened={selectedEvent !== null}
                onClose={() => setSelectedEvent(null)}
                title={selectedEvent?.title}
                centered
                styles={{
                    // Colour bar tying the modal to its calendar block, plus a
                    // subtle wash of the event colour behind the header.
                    content: eventColorName
                        ? { borderInlineStart: `4px solid ${colorVar("filled")}` }
                        : undefined,
                    header: eventColorName
                        ? { backgroundColor: colorVar("light") }
                        : undefined,
                }}
            >
                {selectedEvent && (
                    // Extra top padding: the header (title) sits flush against
                    // the first detail row otherwise.
                    <Stack gap="xs" pt="md">
                        {selectedActivityMeta && (
                            <>
                                <Group gap="sm" align="flex-start" wrap="nowrap">
                                    <selectedActivityMeta.icon
                                        size={16}
                                        style={{ marginTop: 3, flexShrink: 0 }}
                                    />
                                    <Text size="sm">
                                        <b>Type:</b> {selectedActivityMeta.label}
                                    </Text>
                                </Group>
                                <Divider />
                            </>
                        )}
                        <Group gap="sm" align="flex-start" wrap="nowrap">
                            <IconClock size={16} style={{ marginTop: 3, flexShrink: 0 }} />
                            <Text size="sm">
                                <b>Time:</b>{" "}
                                {dayjs(selectedEvent.start).format("HH:mm")}-
                                {dayjs(selectedEvent.end).format("HH:mm")} •{" "}
                                {dayjs(selectedEvent.start).format("dddd, D MMMM YYYY")}
                            </Text>
                        </Group>
                        <Divider />
                        <Group gap="sm" align="flex-start" wrap="nowrap">
                            <IconMapPin size={16} style={{ marginTop: 3, flexShrink: 0 }} />
                            <Text size="sm">
                                <b>Location:</b>{" "}
                                {selectedEvent.payload?.resource.extras?.location_long}
                            </Text>
                        </Group>
                        {selectedEvent.payload?.resource.extras?.description && (
                            <>
                                <Divider />
                                <Group gap="sm" align="flex-start" wrap="nowrap">
                                    <IconFileText size={16} style={{ marginTop: 3, flexShrink: 0 }} />
                                    <Text size="sm">
                                        <b>Details:</b>{" "}
                                        {selectedEvent.payload.resource.extras.description}
                                    </Text>
                                </Group>
                            </>
                        )}
                        {selectedEvent.payload?.resource.staff_member && (
                            <>
                                <Divider />
                                <Group gap="sm" align="flex-start" wrap="nowrap">
                                    <IconUser size={16} style={{ marginTop: 3, flexShrink: 0 }} />
                                    <Text size="sm">
                                        <b>Staff:</b> {selectedEvent.payload.resource.staff_member}
                                    </Text>
                                </Group>
                            </>
                        )}
                        {selectedEvent.payload?.resource.weeks && (
                            <>
                                <Divider />
                                <Group gap="sm" align="flex-start" wrap="nowrap">
                                    <IconCalendarWeek size={16} style={{ marginTop: 3, flexShrink: 0 }} />
                                    <Text size="sm">
                                        <b>Weeks:</b>{" "}
                                        {formatWeeks(selectedEvent.payload.resource.weeks)}
                                    </Text>
                                </Group>
                            </>
                        )}
                    </Stack>
                )}
            </Modal>
        </Container>
    );
}
