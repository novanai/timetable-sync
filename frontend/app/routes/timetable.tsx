import type { Route } from "./+types/timetable";
import { Modal, Stack, Text } from "@mantine/core";
import { useMediaQuery } from "@mantine/hooks";
import { DayView, WeekView, type ScheduleEventData, type ScheduleViewLevel } from "@mantine/schedule";
import dayjs from "dayjs";
import { useCallback, useEffect, useMemo, useState } from "react";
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
    formatWeeks,
    parseScheduleEvents,
    type TimetableScheduleEvent,
} from "~/lib/calendar";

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
    // The date currently shown by the schedule views, as `YYYY-MM-DD`.
    const [date, setDate] = useState(() => dayjs().format("YYYY-MM-DD"));
    // View level chosen via the day/week/month/year buttons in the view header;
    // `null` means "follow the screen size" (day on mobile, week otherwise).
    const [viewLevel, setViewLevel] = useState<ScheduleViewLevel | null>(null);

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

    // Keep the URL in sync with the selections…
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
                return next;
            },
            { replace: true }
        );
    }, [selections, setSearchParams]);

    // …and fetch events whenever they change.
    useEffect(() => {
        const hasSelections = TIMETABLE_CATEGORIES.some(({ id }) => selections[id].length > 0);
        if (!hasSelections) {
            setEvents([]);
            return;
        }

        let cancelled = false;
        fetchCalendarEvents(selections)
            .then((data) => {
                if (!cancelled) setEvents(parseScheduleEvents(data));
            })
            .catch((err) => {
                console.error("Failed to load timetable events", err);
                if (!cancelled) setEvents([]);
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
                onEventClick={handleEventClick}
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
                onEventClick={handleEventClick}
            />
        );

    return (
        <>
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
                    />
                ))}
            </Stack>

            <div style={{ marginTop: "1rem" }}>{scheduleView}</div>

            <Modal
                opened={selectedEvent !== null}
                onClose={() => setSelectedEvent(null)}
                title={selectedEvent?.title}
            >
                {selectedEvent && (
                    <>
                        <Text>
                            🕑 <b>Time:</b>{" "}
                            {dayjs(selectedEvent.start).format("HH:mm")}-
                            {dayjs(selectedEvent.end).format("HH:mm")} •{" "}
                            {dayjs(selectedEvent.start).format("dddd, D MMMM YYYY")}
                        </Text>
                        <Text>
                            📄 <b>Details:</b>{" "}
                            {selectedEvent.payload?.resource.extras?.description}
                        </Text>
                        <Text>
                            📍 <b>Location:</b>{" "}
                            {selectedEvent.payload?.resource.extras?.location_long}
                        </Text>
                        {selectedEvent.payload?.resource.staff_member && (
                            <Text>
                                🧑‍🏫 <b>Staff:</b> {selectedEvent.payload.resource.staff_member}
                            </Text>
                        )}
                        {selectedEvent.payload?.resource.weeks && (
                            <Text>
                                🗓️ <b>Weeks:</b>{" "}
                                {formatWeeks(selectedEvent.payload.resource.weeks)}
                            </Text>
                        )}
                    </>
                )}
            </Modal>
        </>
    );
}
