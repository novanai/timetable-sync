import type { Route } from "./+types/timetable";
import { Modal, Tabs, Text } from "@mantine/core";
import { useMediaQuery } from "@mantine/hooks";
import { DayView, WeekView, type ScheduleEventData } from "@mantine/schedule";
import dayjs from "dayjs";
import { useCallback, useEffect, useState } from "react";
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
    const [activeTab, setActiveTab] = useState<CategoryId>(TIMETABLE_CATEGORIES[0].id);
    // The date currently shown by the schedule views, as `YYYY-MM-DD`.
    const [date, setDate] = useState(() => dayjs().format("YYYY-MM-DD"));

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

    const loadOptions = useCallback(
        (query: string) => searchCategoryItems(activeTab, query),
        [activeTab]
    );

    // The schedule views hand back their generic event type; ours just carries
    // the raw API payload, so cast once at the boundary.
    const handleEventClick = (event: ScheduleEventData) =>
        setSelectedEvent(event as TimetableScheduleEvent);

    const scheduleView = isMobile ? (
        <DayView
            date={date}
            onDateChange={setDate}
            events={events}
            startTime="08:00:00"
            endTime="19:00:00"
            startScrollTime="08:00:00"
            withAllDaySlot={false}
            onEventClick={handleEventClick}
        />
    ) : (
        <WeekView
            date={date}
            onDateChange={setDate}
            events={events}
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
            <Tabs value={activeTab} onChange={(value) => setActiveTab(value as CategoryId)} mb="md">
                <Tabs.List>
                    {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                        <Tabs.Tab key={id} value={id}>
                            {label}
                        </Tabs.Tab>
                    ))}
                </Tabs.List>
            </Tabs>

            <SearchSelect
                key={activeTab}
                name={`select-${activeTab}`}
                placeholder={`Choose ${activeTab}...`}
                searchNoun={activeTab}
                loadOptions={loadOptions}
                value={selections[activeTab]}
                onChange={updateSelection(activeTab)}
            />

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
